"""Recunoaște codul, marca, modelul și unitatea din conversație și caută codul în baza de date."""
import re
from dataclasses import dataclass
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from entities import ErrorCode

COD_ERR = re.compile(r"\berr(?:or)?\.?\s*[-:]?\s*(\d{1,3})\b", re.IGNORECASE)
COD_SPN_FMI = re.compile(r"\bspn\s*[:=]?\s*(\d{1,6})\W+fmi\s*[:=]?\s*(\d{1,2})\b", re.IGNORECASE)
COD_PUNCT = re.compile(r"\b(\d{2,6})[./](\d{1,2})\b")
MODEL_POSIBIL = re.compile(r"\b\d{4}[A-Z]{0,3}\b", re.IGNORECASE)


@dataclass
class Context:
    """Ce știm până acum din conversație."""
    cod: Optional[str] = None
    marca: Optional[str] = None
    model: Optional[str] = None
    model_necunoscut: Optional[str] = None
    unitate: Optional[str] = None


def extrage_cod(text: str) -> tuple[Optional[str], str]:
    """Întoarce codul în forma din baza de date și textul rămas fără el."""
    for tipar in (COD_SPN_FMI, COD_PUNCT):
        gasit = tipar.search(text)
        if gasit:
            cod = f"{int(gasit[1])}.{int(gasit[2]):02d}"
            return cod, text.replace(gasit[0], " ")
    gasit = COD_ERR.search(text)
    if gasit:
        return f"Err {int(gasit[1]):02d}", text.replace(gasit[0], " ")
    return None, text


def contine(text: str, cuvant: str) -> bool:
    return re.search(rf"\b{re.escape(cuvant)}\b", text, re.IGNORECASE) is not None


def citeste_conversatia(db: Session, mesaje: list[str]) -> tuple[Context, bool]:
    """Parcurge mesajele utilizatorului, de la primul la ultimul.

    Al doilea rezultat spune dacă ultimul mesaj a adus vreo informație.
    """
    marci = [m for (m,) in db.query(ErrorCode.marca).distinct()]
    modele = [m for (m,) in db.query(func.unnest(ErrorCode.modele)).distinct()]
    unitati = [u for (u,) in db.query(ErrorCode.unitate).distinct() if u]

    ctx = Context()
    informatie_noua = False
    for text in mesaje:
        cod, rest = extrage_cod(text)
        marca = next((m for m in marci if contine(rest, m)), None)
        # „9570” este recunoscut și fără „STS”.
        model = next((m for m in modele if contine(rest, m.split()[0])), None)
        unitate = next((u for u in unitati if contine(rest, u)), None)
        posibil = None if model else MODEL_POSIBIL.search(rest)

        if cod:
            ctx.cod, ctx.unitate = cod, None       # cod nou, unitatea veche nu mai e valabilă
        if marca:
            ctx.marca = marca
        if model:
            ctx.model, ctx.model_necunoscut = model, None
        elif posibil:
            ctx.model, ctx.model_necunoscut = None, posibil[0]
        if unitate:
            ctx.unitate = unitate
        informatie_noua = bool(cod or marca or model or posibil or unitate)
    return ctx, informatie_noua


def descrie(rand: ErrorCode) -> str:
    """Textul unui cod, exact cum apare în manual."""
    nume = f"{rand.unitate} {rand.cod}" if rand.unitate else rand.cod
    linii = [f"{nume}: {rand.descriere}"]
    if rand.sistem:
        linii.append(f"Sistem: {rand.sistem}")
    if rand.prioritate:
        linii.append(f"Prioritate: {rand.prioritate}")
    if rand.cauza:
        linii.append(f"Cauză: {rand.cauza}")
    if rand.efect:
        linii.append(f"Efect: {rand.efect}")
    if rand.actiune:
        linii.append(f"Ce faci: {rand.actiune}")
    return "\n".join(linii)


def raspunde(db: Session, mesaje: list[str]) -> tuple[str, list[ErrorCode]]:
    """Întoarce răspunsul și rândurile din baza de date pe care se bazează."""
    ctx, informatie_noua = citeste_conversatia(db, mesaje)

    if not ctx.cod or not informatie_noua:
        return "Scrie codul de eroare de pe ecran, împreună cu marca și modelul utilajului.", []

    interogare = db.query(ErrorCode).filter(ErrorCode.cod == ctx.cod)
    if ctx.marca:
        interogare = interogare.filter(ErrorCode.marca == ctx.marca)
    randuri = interogare.order_by(ErrorCode.unitate, ErrorCode.pagina).all()

    if not randuri:
        return f"Nu am găsit codul {ctx.cod} în manualele pe care le am.", []

    if ctx.model_necunoscut:
        modele = sorted({m for r in randuri for m in r.modele})
        return (
            f"Nu am manualul pentru modelul {ctx.model_necunoscut}. Codul {ctx.cod} apare la "
            f"{', '.join(modele)}, dar la utilajul tău poate însemna altceva.", []
        )

    if not ctx.model:
        return f"Ce marcă și ce model are utilajul? Codul {ctx.cod} poate însemna altceva la alt model.", []

    randuri = [r for r in randuri if ctx.model in r.modele]
    if not randuri:
        return f"Codul {ctx.cod} nu apare în manualul pentru {ctx.model}.", []

    unitati = sorted({r.unitate for r in randuri if r.unitate})
    if ctx.unitate:
        randuri = [r for r in randuri if r.unitate == ctx.unitate]
        if not randuri:
            return (
                f"Codul {ctx.cod} nu apare la unitatea {ctx.unitate}. "
                f"La {ctx.model} apare la: {', '.join(unitati)}.", []
            )
    elif len(unitati) > 1:
        variante = "\n".join(f"- {r.unitate} ({r.sistem or 'sistem neprecizat'}): {r.descriere}" for r in randuri)
        return (
            f"Codul {ctx.cod} apare la mai multe unități de control:\n{variante}\n"
            f"Ce scrie pe ecran înaintea codului: {', '.join(unitati)}?", []
        )

    return "\n\n".join(descrie(r) for r in randuri), randuri
