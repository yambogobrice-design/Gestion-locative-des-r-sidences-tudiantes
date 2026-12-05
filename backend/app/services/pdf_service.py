"""Génération des documents PDF : reçus et quitus (reportlab)."""

from pathlib import Path

from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from app.core.config import settings
from app.models import Paiement, Quitus, Utilisateur


class PdfService:
    """Produit les pièces PDF dans le volume privé DOCUMENTS_DIR (ENF-04)."""

    def __init__(self) -> None:
        settings.DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

    def _nouveau_canvas(self, chemin: Path):
        pdf = canvas.Canvas(str(chemin), pagesize=A5)
        pdf.setTitle("ResiGest")
        return pdf

    def generer_recu(self, paiement: Paiement, etudiant: Utilisateur) -> Path:
        chemin = settings.DOCUMENTS_DIR / f"recu_{paiement.id}.pdf"
        pdf = self._nouveau_canvas(chemin)
        w, h = A5
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawCentredString(w / 2, h - 25 * mm, "ResiGest — Reçu de paiement")
        pdf.setFont("Helvetica", 11)
        lignes = [
            f"Reçu n° : {paiement.numero_recu}",
            f"Date du versement : {paiement.date_versement.isoformat()}",
            f"Étudiant : {etudiant.nom.upper()} {etudiant.prenom}",
            f"Type : {'Loyer' if paiement.type.value == 'LOYER' else 'Caution'}",
            f"Période concernée : {paiement.periode_concernee or '-'}",
            f"Montant : {paiement.montant:.2f} FCFA",
            f"Référence du versement : {paiement.reference_paiement}",
        ]
        y = h - 45 * mm
        for ligne in lignes:
            pdf.drawString(20 * mm, y, ligne)
            y -= 7 * mm
        pdf.save()
        return chemin

    def generer_quitus(self, quitus: Quitus, attribution) -> Path:
        chemin = settings.DOCUMENTS_DIR / f"quitus_{quitus.id}.pdf"
        pdf = self._nouveau_canvas(chemin)
        w, h = A5
        etudiant = attribution.demande.etudiant.utilisateur
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawCentredString(w / 2, h - 25 * mm, "ResiGest — Quitus")
        pdf.setFont("Helvetica", 11)
        lignes = [
            f"Quitus n° : {quitus.numero_quitus}",
            f"Date d'émission : {quitus.date_emission.isoformat(sep=' ', timespec='minutes')}",
            f"Étudiant : {etudiant.nom.upper()} {etudiant.prenom}",
            f"Chambre : {attribution.chambre.batiment.code} {attribution.chambre.numero}",
            f"Solde apuré : {'Oui' if quitus.solde_apure else 'Non'}",
            f"Montant restitué : {quitus.montant_restitue:.2f} FCFA",
            f"Montant retenu : {quitus.montant_retenu:.2f} FCFA",
        ]
        y = h - 45 * mm
        for ligne in lignes:
            pdf.drawString(20 * mm, y, ligne)
            y -= 7 * mm
        pdf.save()
        return chemin
