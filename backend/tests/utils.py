"""Utilitaires des tests : fabriques de données fictives (ENF-02)."""

from datetime import date, timedelta
from decimal import Decimal

from app.core.security import create_access_token, hash_password
from app.models import (
    Attribution,
    Batiment,
    Campus,
    Chambre,
    DemandeLogement,
    EcheanceLoyer,
    Etudiant,
    QuitusSemestriel,
    Utilisateur,
)
from app.models.enums import (
    GenreBatiment,
    Role,
    StatutDemande,
    StatutQuitusSemestriel,
    TypeChambre,
)

MDP = "password"
ANNEE = "2026-2027"


def creer_utilisateur(
    db,
    identifiant: str,
    role: Role,
    nom: str = "TEST",
    prenom: str = "Test",
    campus: Campus | None = None,
) -> Utilisateur:
    user = Utilisateur(
        identifiant=identifiant,
        nom=nom,
        prenom=prenom,
        email=f"{identifiant}@example.org",
        mot_de_passe_hash=hash_password(MDP),
        role=role,
        campus_id=campus.id if campus else None,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def creer_etudiant(
    db,
    identifiant: str,
    matricule: str = "2026-0999",
    autorisation: bool = True,
    nom: str = "TEST",
    prenom: str = "Etudiant",
    quitus_valide: bool = True,
    sexe: str | None = None,
) -> Utilisateur:
    """Étudiant fictif ; par défaut son quitus du S1 est validé (verrou US02)."""
    user = creer_utilisateur(db, identifiant, Role.ETUDIANT, nom, prenom)
    db.add(
        Etudiant(
            utilisateur_id=user.id,
            matricule=matricule,
            annee_academique=ANNEE,
            autorisation_acces_valide=autorisation,
            sexe=sexe,
        )
    )
    db.flush()
    if quitus_valide:
        db.add(
            QuitusSemestriel(
                etudiant_id=user.id,
                semestre=f"{ANNEE}-S1",
                montant_declare=Decimal("250000.00"),
                reference_versement=f"VIR-{matricule}",
                statut=StatutQuitusSemestriel.VALIDE,
            )
        )
    db.commit()
    return user


def headers(user: Utilisateur) -> dict:
    return {
        "Authorization": f"Bearer {create_access_token(user.id, user.role.value)}"
    }


def creer_campus(db, nom: str = "Ouagadougou") -> Campus:
    campus = Campus(nom=nom, localisation="Rue de la Science")
    db.add(campus)
    db.commit()
    db.refresh(campus)
    return campus


def creer_batiment(db, campus: Campus, code: str = "B2") -> Batiment:
    batiment = Batiment(
        campus_id=campus.id, code=code, genre_habituel=GenreBatiment.MASCULIN
    )
    db.add(batiment)
    db.commit()
    db.refresh(batiment)
    return batiment


def creer_chambre(
    db,
    batiment: Batiment,
    numero: str = "101",
    type_chambre: TypeChambre = TypeChambre.SIMPLE,
    loyer: Decimal = Decimal("30000.00"),
) -> Chambre:
    chambre = Chambre(
        batiment_id=batiment.id,
        numero=numero,
        type_chambre=type_chambre,
        capacite=1 if type_chambre == TypeChambre.SIMPLE else 2,
        places_disponibles=1 if type_chambre == TypeChambre.SIMPLE else 2,
        loyer_mensuel=loyer,
    )
    db.add(chambre)
    db.commit()
    db.refresh(chambre)
    return chambre


def creer_demande(
    db,
    etudiant_user: Utilisateur,
    campus: Campus,
    statut: StatutDemande = StatutDemande.EN_ATTENTE,
    reference: str = "DEM-2026-000001",
    type_chambre: TypeChambre = TypeChambre.SIMPLE,
) -> DemandeLogement:
    demande = DemandeLogement(
        reference_suivi=reference,
        etudiant_id=etudiant_user.id,
        campus_id=campus.id,
        annee_universitaire=ANNEE,
        type_chambre_souhaite=type_chambre,
        avec_caution=True,
        statut=statut,
    )
    db.add(demande)
    db.commit()
    db.refresh(demande)
    return demande


def creer_attribution(
    db,
    demande: DemandeLogement,
    chambre: Chambre,
    echeance_echue: bool = False,
) -> Attribution:
    """Attribue directement en base et décrémente la place."""
    chambre.places_disponibles -= 1
    attribution = Attribution(demande_id=demande.id, chambre_id=chambre.id)
    db.add(attribution)
    db.commit()
    db.refresh(attribution)
    echeance = EcheanceLoyer(
        attribution_id=attribution.id,
        periode_concernee=f"{ANNEE}-S1",
        date_echeance=(
            date.today() - timedelta(days=30) if echeance_echue else date.today() + timedelta(days=30)
        ),
        montant_du=chambre.loyer_mensuel * 6,
    )
    db.add(echeance)
    db.commit()
    return attribution


def parcours_attribution(db, suffixe: str = "a", echeance_echue: bool = False):
    """Montage complet : campus, gestionnaire, concierge, étudiant, demande
    validée et attribuée. Renvoie un dict des objets créés."""
    campus = creer_campus(db, nom=f"Ouagadougou-{suffixe}")
    batiment = creer_batiment(db, campus)
    chambre = creer_chambre(db, batiment)
    gestion = creer_utilisateur(db, f"gestion{suffixe}", Role.GESTIONNAIRE_DSG)
    concierge = creer_utilisateur(
        db, f"concierge{suffixe}", Role.CONCIERGE, campus=campus
    )
    etudiant = creer_etudiant(db, f"etudiant{suffixe}", matricule=f"2026-1{suffixe}")
    demande = creer_demande(
        db,
        etudiant,
        campus,
        statut=StatutDemande.VALIDEE,
        reference=f"DEM-2026-0{suffixe}",
    )
    attribution = creer_attribution(db, demande, chambre, echeance_echue)
    return {
        "campus": campus,
        "batiment": batiment,
        "chambre": chambre,
        "gestion": gestion,
        "concierge": concierge,
        "etudiant": etudiant,
        "demande": demande,
        "attribution": attribution,
    }
