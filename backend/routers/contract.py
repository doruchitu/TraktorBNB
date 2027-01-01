from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from fpdf import FPDF
from sqlalchemy.orm import Session

import entities
from auth import get_current_user, get_db

router = APIRouter(prefix="/contract", tags=["Contract"])

BACKEND_DIR = Path(__file__).resolve().parent.parent
FONT_NORMAL = BACKEND_DIR / "fonts" / "DejaVuSans.ttf"
FONT_BOLD = BACKEND_DIR / "fonts" / "DejaVuSans-Bold.ttf"
LOGO = BACKEND_DIR / "static" / "FAVICON.png"

INALTIME_SEMNATURI = 50

CLAUZE = [
    "1. Locatarul se obligă să utilizeze utilajul conform destinației sale și cu respectarea normelor tehnice.",
    "2. Locatarul răspunde de orice daune produse utilajului pe perioada închirierii.",
    "3. Utilajul va fi returnat în aceeași stare în care a fost preluat, cu rezervorul de combustibil plin.",
    "4. În caz de defecțiune tehnică apărută din vina locatarului, acesta suportă costurile de reparație.",
    "5. Plata se efectuează integral înainte de preluarea utilajului.",
    "6. Contractul intră în vigoare la data aprobării rezervării pe platforma TraktorShare.",
    "7. Litigiile se soluționează pe cale amiabilă sau prin instanțele competente din România.",
]


class ContractPDF(FPDF):
    def __init__(self):
        super().__init__()
        self.add_font("DejaVu", "", FONT_NORMAL)
        self.add_font("DejaVu", "B", FONT_BOLD)
        self.set_auto_page_break(auto=True, margin=15)

    def header(self):
        if LOGO.exists():
            self.image(LOGO, x=15, y=10, w=16)

        self.set_y(12)
        self.set_font("DejaVu", "B", 20)
        self.set_text_color(26, 46, 26)
        self.cell(0, 10, "TraktorShare", align="C", new_x="LMARGIN", new_y="NEXT")

        self.set_font("DejaVu", "", 11)
        self.set_text_color(100, 100, 100)
        self.cell(0, 8, "Model de contract de închiriere utilaj agricol", align="C", new_x="LMARGIN", new_y="NEXT")

        self.ln(6)
        self.set_draw_color(26, 46, 26)
        self.set_line_width(0.8)
        self.line(15, self.get_y(), 195, self.get_y())
        self.ln(6)

    def footer(self):
        self.set_y(-15)
        self.set_font("DejaVu", "", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"TraktorShare - Document orientativ | Pagina {self.page_no()}", align="C")

    def titlu_sectiune(self, titlu):
        self.set_font("DejaVu", "B", 12)
        self.set_text_color(26, 46, 26)
        self.set_fill_color(232, 245, 232)
        self.cell(0, 9, f"  {titlu}", fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(3)

    def subtitlu(self, text):
        self.set_font("DejaVu", "B", 10)
        self.set_text_color(26, 46, 26)
        self.cell(0, 7, text, new_x="LMARGIN", new_y="NEXT")

    def rand(self, eticheta, valoare):
        self.set_font("DejaVu", "B", 10)
        self.set_text_color(80, 80, 80)
        self.cell(60, 7, f"{eticheta}:", new_x="RIGHT", new_y="TOP")
        self.set_font("DejaVu", "", 10)
        self.set_text_color(30, 30, 30)
        # multi_cell trece pe rândul următor când textul e lung
        self.multi_cell(0, 7, str(valoare), align="L", new_x="LMARGIN", new_y="NEXT")

    def persoana(self, rol, user):
        self.subtitlu(rol)
        self.rand("  Nume complet", f"{user.nume} {user.prenume}")
        self.rand("  Email", user.email)
        self.rand("  Telefon", user.telefon or "—")


def genereaza_contract(booking) -> bytes:
    utilaj = booking.utilaj
    proprietar = utilaj.owner
    client = booking.client
    zile = (booking.data_end.date() - booking.data_start.date()).days + 1
    total = zile * utilaj.pret_zi

    pdf = ContractPDF()
    pdf.add_page()

    pdf.set_font("DejaVu", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(
        0, 6, f"Nr. contract: TS-{booking.id:04d} | Generat la: {date.today().strftime('%d.%m.%Y')}",
        new_x="LMARGIN", new_y="NEXT",
    )
    pdf.ln(6)

    pdf.titlu_sectiune("PĂRȚI CONTRACTANTE")
    pdf.persoana("PROPRIETAR (Locator):", proprietar)
    pdf.ln(3)
    pdf.persoana("CLIENT (Locatar):", client)
    pdf.ln(4)

    pdf.titlu_sectiune("OBIECTUL CONTRACTULUI")
    pdf.rand("Marca", utilaj.marca)
    pdf.rand("Model", utilaj.model)
    pdf.rand("Putere", f"{utilaj.putere_cp} CP" if utilaj.putere_cp else "—")
    pdf.rand("Județ", utilaj.judet)
    if utilaj.descriere:
        pdf.rand("Descriere", utilaj.descriere)
    pdf.ln(4)

    pdf.titlu_sectiune("PERIOADA ȘI PREȚUL")
    pdf.rand("Data de început", booking.data_start.strftime("%d.%m.%Y"))
    pdf.rand("Data de sfârșit", booking.data_end.strftime("%d.%m.%Y"))
    pdf.rand("Număr de zile", zile)
    pdf.rand("Preț pe zi", f"{utilaj.pret_zi:.2f} RON")
    pdf.ln(2)
    pdf.set_font("DejaVu", "B", 12)
    pdf.set_text_color(26, 46, 26)
    pdf.set_fill_color(232, 213, 163)
    pdf.cell(0, 10, f"  TOTAL DE PLATĂ: {total:.2f} RON", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.titlu_sectiune("CLAUZE ȘI CONDIȚII")
    pdf.set_font("DejaVu", "", 9)
    pdf.set_text_color(60, 60, 60)
    for clauza in CLAUZE:
        pdf.multi_cell(0, 6, clauza, align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
    pdf.ln(4)

    # Semnăturile rămân împreună, pe aceeași pagină
    if pdf.will_page_break(INALTIME_SEMNATURI):
        pdf.add_page()
    pdf.titlu_sectiune("SEMNĂTURI")
    pdf.ln(4)
    pdf.set_font("DejaVu", "", 10)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(95, 6, "PROPRIETAR", align="C", new_x="RIGHT", new_y="TOP")
    pdf.cell(95, 6, "CLIENT", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(16)
    pdf.set_draw_color(100, 100, 100)
    pdf.set_line_width(0.3)
    pdf.line(20, pdf.get_y(), 95, pdf.get_y())
    pdf.line(115, pdf.get_y(), 190, pdf.get_y())
    pdf.ln(4)
    pdf.set_font("DejaVu", "", 9)
    pdf.cell(95, 5, f"{proprietar.nume} {proprietar.prenume}", align="C", new_x="RIGHT", new_y="TOP")
    pdf.cell(95, 5, f"{client.nume} {client.prenume}", align="C", new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())


@router.get("/{booking_id}")
def download_contract(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: entities.User = Depends(get_current_user),
):
    booking = db.query(entities.Booking).filter(entities.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Rezervarea nu a fost găsită")
    if booking.client_id != current_user.id and booking.utilaj.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Nu ai acces la acest contract")
    if booking.status not in [entities.BookingStatus.APPROVED, entities.BookingStatus.COMPLETED]:
        raise HTTPException(status_code=400, detail="Contractul e disponibil doar pentru rezervări aprobate sau finalizate")

    return Response(
        content=genereaza_contract(booking),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=contract_TS_{booking.id:04d}.pdf"},
    )
