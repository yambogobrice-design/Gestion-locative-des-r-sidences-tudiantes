"use client";

import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import {
  AnalyseApi,
  AttestationApi,
  AttributionApi,
  ChambreApi,
  DemandeApi,
  EtudiantApi,
  ErreurApi,
  MoiApi,
  NotificationApi,
  QuitusApi,
  RoleApi,
  StatutDemandeApi,
  StatutQuitusApi,
  SuiviApi,
  appelApi,
  enregistrerJeton,
  lireJeton,
  lister,
  montant,
  versMontant,
} from "./api";
import {
  Attestation,
  AttributionExceptionnelle,
  AttributionResume,
  Chambre,
  Constat,
  Demande,
  EtatApplication,
  EtatDesLieux,
  Etudiant,
  EvenementHistorique,
  Gravite,
  LIBELLES_DEGAT,
  Notification,
  Paiement,
  Passeport,
  QuitusSemestre,
  Role,
  StatutDemande,
  StatutQuitus,
  TypeChambre,
  TypeDegat,
  ZONES,
  etatVide,
  formatDate,
  formatFCFA,
  genreBatiment,
  nomComplet,
  semestreDepuisApi,
  semestreVersApi,
} from "./data";

// L'Ã©tat des Ã©crans est chargÃ© depuis l'API ResiGest selon le profil connectÃ© ;
// chaque action (dispatch) appelle l'API puis recharge l'Ã©tat.

export interface Session {
  role: Role;
  roleApi: RoleApi;
  nom: string;
  email: string;
  identifiant: string;
  etudiantId?: string;
  moi: MoiApi;
}

export type Action =
  | { type: "decider"; demandeId: string; statut: StatutDemande; motif?: string; auteur: string }
  | { type: "attribuer"; demandeId: string; chambreId: string; exceptionnelle?: AttributionExceptionnelle; auteur: string }
  | {
      type: "deposer";
      etudiantId: string;
      annee: string;
      typeSouhaite: TypeChambre;
      reprise: boolean;
      avecCaution: boolean;
      chambreReprise?: string;
      commentaire?: string;
      auteur: string;
    }
  | { type: "soumettreQuitus"; etudiantId: string; info: Pick<QuitusSemestre, "semestre" | "reference" | "montantDeclare"> }
  | { type: "deciderQuitus"; etudiantId: string; valide: boolean; motif?: string }
  | { type: "delivrerAttestation"; etudiantId: string; annee: string; auteur: string }
  | { type: "validerPaiement"; paiementId: string; reference: string; montant: number; date: string }
  | { type: "remettreCles"; demandeId: string; edl: Omit<EtatDesLieux, "id" | "type" | "date">; auteur: string }
  | { type: "basculerMaintenance"; chambreId: string }
  // Passeport de chambre (US13)
  | { type: "analyserPasseport"; attributionUuid: string; formulaire: FormData }
  | { type: "corrigerConstat"; passeportId: string; constatId: string; decision: "CONFIRMER" | "ECARTER"; motif?: string }
  | { type: "verifierZone"; passeportId: string; zone: string; paire: number; motif?: string }
  | { type: "reprendrePhotos"; passeportId: string; motif?: string }
  | { type: "envoyerPasseport"; passeportId: string; auteur: string }
  | { type: "deciderRetenue"; passeportId: string; retenue: number; motif?: string; auteur: string }
  | { type: "annulerDemande"; demandeId: string; motif?: string }
  | { type: "joindrePreuve"; quitusId: string; fichier: File }
  | { type: "validerDossierConcierge"; attributionUuid: string }
  | { type: "ajouterPhotosEntree"; attributionUuid: string; photos: File[] }
  | { type: "marquerNotifsLues"; ids?: string[] };

// --- Correspondances entre l'API et les Ã©crans -----------------------------------------

const ROLES: Record<RoleApi, Role> = {
  ETUDIANT: "etudiant",
  GESTIONNAIRE_DSG: "dsg",
  RESPONSABLE_DSG: "dsg",
  CONCIERGE: "concierge",
  COMPTABLE: "comptable",
};

// Une demande clÃ´turÃ©e (sortie de la rÃ©sidence) reste affichÃ©e comme attribuÃ©e.
const STATUTS: Record<StatutDemandeApi, StatutDemande> = {
  EN_ATTENTE: "soumise",
  EN_INSTRUCTION: "en_instruction",
  LISTE_ATTENTE: "liste_attente",
  VALIDEE: "validee",
  ATTRIBUEE: "attribuee",
  REJETEE: "rejetee",
  CLOTUREE: "attribuee",
  ANNULEE: "annulee",
};

const STATUTS_API: Partial<Record<StatutDemande, StatutDemandeApi>> = {
  en_instruction: "EN_INSTRUCTION",
  liste_attente: "LISTE_ATTENTE",
  validee: "VALIDEE",
  rejetee: "REJETEE",
};

const QUITUS: Record<StatutQuitusApi, StatutQuitus> = { EN_ATTENTE: "soumis", VALIDE: "valide", REFUSE: "rejete" };

const ACTION_STATUT: Record<StatutDemande, string> = {
  soumise: "Demande dÃ©posÃ©e",
  en_instruction: "Instruction ouverte",
  validee: "Demande validÃ©e",
  liste_attente: "Mise en liste d'attente",
  attribuee: "Chambre attribuÃ©e",
  rejetee: "Demande rejetÃ©e",
  annulee: "Demande annulÃ©e",
};

const versType = (t: "SIMPLE" | "DOUBLE"): TypeChambre => (t === "SIMPLE" ? "simple" : "double");
const libelleChambre = (a: { batiment_code: string; chambre_numero: string }) => `${a.batiment_code}-${a.chambre_numero}`;

function versChambre(c: ChambreApi): Chambre {
  return {
    id: `${c.batiment_code}-${c.numero}`,
    uuid: c.id,
    batiment: c.batiment_code,
    numero: c.numero,
    type: versType(c.type_chambre),
    capacite: c.capacite,
    occupants: c.occupants,
    etat: c.en_maintenance ? "maintenance" : "disponible",
    loyerSemestre: montant(c.loyer_mensuel) * 6,
  };
}

function versQuitus(q: QuitusApi): QuitusSemestre {
  const declare = montant(q.montant_declare);
  return {
    uuid: q.id,
    semestre: semestreDepuisApi(q.semestre),
    reference: q.reference_versement,
    montantDeclare: declare,
    // L'API ne reÃ§oit pas le relevÃ© bancaire : le comptable rapproche lui-mÃªme le montant
    // dÃ©clarÃ© ; l'Ã©cran le reprend comme montant retrouvÃ©.
    montantRapproche: declare,
    dateEnvoi: q.date_soumission,
    motif: q.motif ?? undefined,
    dateDecision: q.date_decision ?? undefined,
    preuveDisponible: q.preuve_disponible,
  };
}

/** Dernier quitus de chaque Ã©tudiant (la liste de l'API est triÃ©e du plus rÃ©cent au plus ancien). */
function derniersQuitus(quitus: QuitusApi[]): Map<string, QuitusApi> {
  const parEtudiant = new Map<string, QuitusApi>();
  for (const q of quitus) if (!parEtudiant.has(q.etudiant_id)) parEtudiant.set(q.etudiant_id, q);
  return parEtudiant;
}

function versEtudiant(e: EtudiantApi, quitus?: QuitusApi): Etudiant {
  const statut = quitus?.statut ?? e.quitus_statut;
  return {
    id: e.id,
    matricule: e.matricule,
    nom: e.nom,
    prenom: e.prenom,
    sexe: e.sexe ?? "M",
    // FiliÃ¨re et tÃ©lÃ©phone ne sont pas gÃ©rÃ©s par l'API ResiGest.
    filiere: "â€”",
    email: e.email,
    telephone: "",
    autorisationAcces: e.autorisation_acces_valide,
    quitus: statut ? QUITUS[statut] : "non_soumis",
    quitusInfo: quitus
      ? versQuitus(quitus)
      : e.quitus_reference && e.quitus_semestre
        ? { semestre: semestreDepuisApi(e.quitus_semestre), reference: e.quitus_reference, montantDeclare: 0, dateEnvoi: "" }
        : undefined,
  };
}

function versDemande(d: DemandeApi, etudiants: Etudiant[]): Demande {
  const etu = etudiants.find((e) => e.id === d.etudiant_id);
  const statut = STATUTS[d.statut];
  const h = (date: string, action: string, auteur: string): EvenementHistorique => ({ date, action, auteur });
  const historique = [h(d.date_depot, d.renouvellement ? "Demande dÃ©posÃ©e (renouvellement)" : "Demande dÃ©posÃ©e", etu ? nomComplet(etu) : "Ã‰tudiant")];
  // L'API conserve la derniÃ¨re dÃ©cision (date et motif) : l'historique en est reconstituÃ©.
  if (d.date_decision && statut !== "soumise") {
    const libelle = statut === "attribuee" ? "Demande validÃ©e" : ACTION_STATUT[statut];
    historique.push(h(d.date_decision, libelle + (d.motif ? ` : ${d.motif}` : ""), "DSG"));
  }
  if (d.chambre_libelle) historique.push(h(d.date_decision ?? d.date_depot, `Chambre ${d.chambre_libelle} attribuÃ©e`, "DSG"));
  if (d.cles_remises) historique.push(h(historique[historique.length - 1].date, "ClÃ©s remises, Ã©tat des lieux d'entrÃ©e rÃ©alisÃ©", "Concierge"));
  return {
    id: d.reference_suivi,
    uuid: d.id,
    attributionUuid: d.attribution_id ?? undefined,
    etudiantId: d.etudiant_id,
    annee: d.annee_universitaire,
    avecCaution: d.avec_caution,
    typeSouhaite: versType(d.type_chambre_souhaite),
    dateDepot: d.date_depot,
    reprise: d.renouvellement,
    pieces: { autorisationAcces: !!etu?.autorisationAcces, copiePaiement: etu?.quitus === "valide" },
    statut,
    motif: d.motif ?? undefined,
    chambreId: d.chambre_libelle ?? undefined,
    clesRemises: d.cles_remises,
    historique,
  };
}

function versPaiement(l: SuiviApi): Paiement {
  const periode = l.periode_concernee ?? undefined;
  return {
    id: l.id,
    etudiantId: l.etudiant_id,
    attributionUuid: l.attribution_id,
    chambre: l.chambre,
    nature: l.nature === "LOYER" ? "loyer" : "caution",
    semestre: periode ? semestreDepuisApi(periode) : "Ã€ l'attribution",
    periode,
    montant: montant(l.montant_du),
    reste: montant(l.solde),
    statut: l.statut === "REGLE" ? "valide" : "en_attente",
    recu: l.numero_recu ?? undefined,
    datePaiement: l.statut === "REGLE" ? (l.date_versement ?? undefined) : undefined,
    dateDernierVersement: l.date_versement ?? undefined,
    echeance: l.date_echeance ?? undefined,
  };
}

function versAttribution(a: AttributionApi): AttributionResume {
  return {
    uuid: a.id,
    demandeId: a.reference_suivi ?? a.demande_id,
    etudiantId: a.etudiant_id,
    chambreId: libelleChambre(a),
    date: a.date_attribution,
    clesRemises: a.cles_remises,
    sortieConstatee: a.sortie_constatee,
    dossierValide: a.dossier_valide,
  };
}

/** Demande reconstituÃ©e Ã  partir d'une attribution (le concierge ne lit pas les demandes). */
function demandeDepuisAttribution(a: AttributionApi): Demande {
  const chambre = libelleChambre(a);
  return {
    id: a.reference_suivi ?? a.demande_id,
    uuid: a.demande_id,
    attributionUuid: a.id,
    etudiantId: a.etudiant_id,
    annee: "",
    avecCaution: true,
    typeSouhaite: "simple",
    dateDepot: a.date_attribution,
    reprise: false,
    pieces: { autorisationAcces: true, copiePaiement: true },
    statut: "attribuee",
    chambreId: chambre,
    clesRemises: a.cles_remises,
    dossierValide: a.dossier_valide,
    historique: [{ date: a.date_attribution, action: `Chambre ${chambre} attribuÃ©e`, auteur: "DSG" }],
  };
}

function versAttestation(a: AttestationApi): Attestation {
  return { id: a.numero_attestation, etudiantId: a.etudiant_id, annee: a.annee_concernee, date: a.date_delivrance, auteur: "ComptabilitÃ©" };
}

const TYPES_DEGAT = Object.keys(LIBELLES_DEGAT) as TypeDegat[];

function libelleCorrection(c: Record<string, unknown>): string {
  const id = String(c.constat_id ?? "");
  const zone = ZONES[String(c.zone)] ?? String(c.zone ?? "");
  switch (c.action) {
    case "CONFIRMER":
      return `Constat ${id} confirmÃ©`;
    case "REJETER":
      return `Constat ${id} Ã©cartÃ©${c.commentaire ? ` : ${c.commentaire}` : ""}`;
    case "MODIFIER":
      return `Constat ${id} corrigÃ©`;
    case "AJOUTER":
      return `DÃ©gradation ajoutÃ©e sur place (${zone})`;
    case "VALIDER_ZONE":
      return `Zone ${zone} contrÃ´lÃ©e sur place${c.commentaire ? ` : ${c.commentaire}` : ""}`;
    default:
      return String(c.action ?? "Correction");
  }
}

/** Analyse visuelle de l'API vers le passeport des Ã©crans ; null pour une analyse rejetÃ©e. */
function versPasseport(a: AnalyseApi, attributions: AttributionResume[]): Passeport | null {
  const attribution = attributions.find((x) => x.uuid === a.attribution_id);
  if (!attribution || a.statut === "REJETEE") return null;
  const constats: Constat[] = a.constats.map((c) => ({
    id: c.id,
    zone: c.zone,
    type: TYPES_DEGAT.includes(c.type as TypeDegat) ? (c.type as TypeDegat) : "autre",
    gravite: c.gravite as Gravite,
    confiance: c.confiance ?? 1,
    statut: c.statut,
    bbox: c.bbox_sortie ? { x: c.bbox_sortie.x, y: c.bbox_sortie.y, l: c.bbox_sortie.largeur, h: c.bbox_sortie.hauteur } : undefined,
    corrigeParConcierge: c.corrige_par_concierge,
    montant: montant(c.montant_fcfa),
    paire: c.paire ?? undefined,
    // Sur un constat Ã©cartÃ©, le motif du concierge prime sur l'explication de l'analyse.
    motif: (c.statut === "REJETE" && c.commentaire_concierge) || c.motif || undefined,
  }));
  const trace: EvenementHistorique[] = [
    { date: a.date_creation, action: `Photos d'entrÃ©e et de sortie analysÃ©es (${a.version_methode}) : ${constats.length} constat(s)`, auteur: "Concierge" },
    ...a.historique_corrections.map((c) => ({ date: a.date_maj, action: libelleCorrection(c), auteur: "Concierge" })),
  ];
  if (attribution.sortieConstatee) trace.push({ date: a.date_maj, action: "Proposition envoyÃ©e Ã  la DSG, place libÃ©rÃ©e", auteur: "Concierge" });
  const validee = a.statut === "VALIDEE";
  const retenueValidee = montant(a.retenue_validee_fcfa);
  if (validee) {
    trace.push({
      date: a.date_maj,
      action: `Retenue validÃ©e : ${formatFCFA(retenueValidee)}${a.motif_decision ? ` (motif : ${a.motif_decision})` : ""}`,
      auteur: "Gestionnaire DSG",
    });
  }
  return {
    id: `PAS-${a.date_creation.slice(0, 4)}-${a.id.slice(0, 6).toUpperCase()}`,
    uuid: a.id,
    attributionUuid: a.attribution_id,
    chambreId: attribution.chambreId,
    etudiantId: attribution.etudiantId,
    dateAnalyse: a.date_creation,
    caution: montant(a.caution_fcfa),
    constats,
    // ProposÃ©e Ã  la DSG une fois la sortie enregistrÃ©e par le concierge.
    statut: validee ? "VALIDEE" : a.statut === "PROPOSEE" && attribution.sortieConstatee ? "PROPOSITION" : "ANALYSE",
    decision: validee ? { retenue: retenueValidee, motif: a.motif_decision ?? undefined, auteur: "Gestionnaire DSG", date: a.date_maj } : undefined,
    trace,
    retenue: montant(a.retenue_proposee_fcfa),
    pointsAVerifier: a.zones_a_verifier.map((z) => ({
      niveau: z.niveau,
      zone: z.zone,
      paire: z.paire ?? undefined,
      constatId: z.constat_id ?? undefined,
      detail: z.detail || z.raisons.join(", "),
    })),
    avertissements: a.avertissements,
  };
}

async function suivi(): Promise<SuiviApi[]> {
  try {
    return await appelApi<SuiviApi[]>("/paiements/suivi");
  } catch (e) {
    if (e instanceof ErreurApi && e.statut === 403) return [];
    throw e;
  }
}

async function listeSimple<T>(chemin: string): Promise<T[]> {
  try {
    return await appelApi<T[]>(chemin);
  } catch (e) {
    if (e instanceof ErreurApi && (e.statut === 403 || e.statut === 503)) return [];
    throw e;
  }
}

async function chargerEtat(session: Session): Promise<EtatApplication> {
  const etat = etatVide();
  if (session.role === "etudiant") {
    const [demandes, quitus, lignes, notifs] = await Promise.all([
      lister<DemandeApi>("/demandes/miennes?taille=100"),
      lister<QuitusApi>("/quitus-semestriels?taille=100"),
      suivi(),
      listeSimple<NotificationApi>("/notifications"),
    ]);
    const m = session.moi;
    const dernier = quitus[0];
    etat.etudiants = [
      {
        id: m.id,
        matricule: m.matricule ?? "",
        nom: m.nom,
        prenom: m.prenom,
        sexe: m.sexe ?? "M",
        filiere: "â€”",
        email: m.email ?? "",
        telephone: "",
        autorisationAcces: !!m.autorisation_acces_valide,
        quitus: dernier ? QUITUS[dernier.statut] : "non_soumis",
        quitusInfo: dernier ? versQuitus(dernier) : undefined,
      },
    ];
    etat.demandes = demandes.map((d) => versDemande(d, etat.etudiants));
    etat.paiements = lignes.map(versPaiement);
    // L'Ã©tudiant ne lit pas les chambres : sa chambre est reprise de la demande attribuÃ©e.
    etat.chambres = demandes
      .filter((d) => d.statut === "ATTRIBUEE" && d.chambre_libelle)
      .map((d) => {
        const [batiment, numero] = d.chambre_libelle!.split("-");
        const type = versType(d.type_chambre_souhaite);
        return { id: d.chambre_libelle!, batiment, numero, type, capacite: type === "double" ? 2 : 1, occupants: [m.id], etat: "disponible" as const };
      });
    etat.notifications = notifs.map((n) => ({ id: n.id, type: n.type, message: n.message, entite_id: n.entite_id, lu: n.lu, cree_le: n.cree_le }));
    return etat;
  }

  if (session.role === "comptable") {
    const [etudiants, quitus, lignes, attestations, notifs] = await Promise.all([
      lister<EtudiantApi>("/etudiants?taille=500"),
      lister<QuitusApi>("/quitus-semestriels?taille=100"),
      suivi(),
      listeSimple<AttestationApi>("/attestations"),
      listeSimple<NotificationApi>("/notifications"),
    ]);
    const derniers = derniersQuitus(quitus);
    etat.etudiants = etudiants.map((e) => versEtudiant(e, derniers.get(e.id)));
    etat.paiements = lignes.map(versPaiement);
    etat.attestations = attestations.map(versAttestation);
    etat.notifications = notifs.map((n) => ({ id: n.id, type: n.type, message: n.message, entite_id: n.entite_id, lu: n.lu, cree_le: n.cree_le }));
    return etat;
  }

  if (session.role === "concierge") {
    const [chambres, etudiants, attributions, analyses, notifs] = await Promise.all([
      lister<ChambreApi>("/chambres?taille=100"),
      lister<EtudiantApi>("/etudiants?taille=500"),
      lister<AttributionApi>("/attributions?actives=true&taille=100"),
      listeSimple<AnalyseApi>("/analyses-visuelles"),
      listeSimple<NotificationApi>("/notifications"),
    ]);
    etat.chambres = chambres.map(versChambre);
    etat.etudiants = etudiants.map((e) => versEtudiant(e));
    etat.attributions = attributions.map(versAttribution);
    etat.demandes = attributions.filter((a) => !a.sortie_constatee).map(demandeDepuisAttribution);
    etat.passeports = analyses.map((a) => versPasseport(a, etat.attributions)).filter((p): p is Passeport => p !== null);
    etat.notifications = notifs.map((n) => ({ id: n.id, type: n.type, message: n.message, entite_id: n.entite_id, lu: n.lu, cree_le: n.cree_le }));
    return etat;
  }

  // Gestionnaire ou responsable DSG
  const [chambres, etudiants, demandes, lignes, attributions, analyses, notifs] = await Promise.all([
    lister<ChambreApi>("/chambres?taille=100"),
    lister<EtudiantApi>("/etudiants?taille=500"),
    lister<DemandeApi>("/demandes?taille=100"),
    suivi(),
    lister<AttributionApi>("/attributions?taille=100"),
    listeSimple<AnalyseApi>("/analyses-visuelles"),
    listeSimple<NotificationApi>("/notifications"),
  ]);
  etat.chambres = chambres.map(versChambre);
  etat.etudiants = etudiants.map((e) => versEtudiant(e));
  etat.demandes = demandes.map((d) => versDemande(d, etat.etudiants));
  etat.paiements = lignes.map(versPaiement);
  etat.attributions = attributions.map(versAttribution);
  etat.passeports = analyses.map((a) => versPasseport(a, etat.attributions)).filter((p): p is Passeport => p !== null);
  etat.notifications = notifs.map((n) => ({ id: n.id, type: n.type, message: n.message, entite_id: n.entite_id, lu: n.lu, cree_le: n.cree_le }));
  // Date de fin des occupations exceptionnelles, affichÃ©e sur la fiche de la chambre
  for (const a of attributions) {
    if (!a.date_sortie_prevue) continue;
    const d = etat.demandes.find((x) => x.uuid === a.demande_id);
    if (d) d.exceptionnelle = { debut: formatDate(a.date_attribution), fin: formatDate(a.date_sortie_prevue), autorisePar: "personne habilitÃ©e" };
  }
  return etat;
}

// --- Actions mÃ©tier -------------------------------------------------------------------

const maintenant = () => new Date().toISOString().slice(0, 19);
const texteEdl = (edl: { etat: EtatDesLieux["etat"]; observations: string }) =>
  `Ã‰tat gÃ©nÃ©ral : ${edl.etat === "degrade" ? "dÃ©gradÃ©" : edl.etat}.${edl.observations ? ` ${edl.observations}` : ""}`;
/** Â« 30/06/2027 Â» (Ã©cran) ou Â« 2027-06-30 Â» vers le format ISO de l'API. */
const dateIso = (d: string) => (/^\d{2}\/\d{2}\/\d{4}$/.test(d) ? d.split("/").reverse().join("-") : d);

function introuvable(objet: string): never {
  throw new ErreurApi(404, "INTROUVABLE", `${objet} introuvable : rechargez la page.`);
}

function passeport(etat: EtatApplication, id: string): Passeport & { uuid: string } {
  const p = etat.passeports.find((x) => x.id === id);
  if (!p?.uuid) introuvable("Passeport");
  return p as Passeport & { uuid: string };
}

async function executer(action: Action, etat: EtatApplication): Promise<void> {
  switch (action.type) {
    case "decider": {
      const d = etat.demandes.find((x) => x.id === action.demandeId) ?? introuvable("Demande");
      const statut = STATUTS_API[action.statut] ?? introuvable("DÃ©cision");
      await appelApi(`/demandes/${d.uuid}/statut`, { methode: "PATCH", corps: { statut, motif: action.motif ?? null } });
      return;
    }
    case "attribuer": {
      const d = etat.demandes.find((x) => x.id === action.demandeId) ?? introuvable("Demande");
      const c = etat.chambres.find((x) => x.id === action.chambreId) ?? introuvable("Chambre");
      const etu = etat.etudiants.find((x) => x.id === d.etudiantId);
      // Une demande en liste d'attente est d'abord validÃ©e, puis attribuÃ©e.
      if (d.statut === "liste_attente") {
        await appelApi(`/demandes/${d.uuid}/statut`, { methode: "PATCH", corps: { statut: "VALIDEE", motif: null } });
      }
      await appelApi("/attributions", {
        methode: "POST",
        corps: {
          demande_id: d.uuid,
          chambre_id: c.uuid,
          derogation_mixite: !!etu && genreBatiment(c.batiment) !== etu.sexe,
          derogation_type: c.type !== d.typeSouhaite,
          date_sortie_prevue: action.exceptionnelle ? dateIso(action.exceptionnelle.fin) : null,
          autorise_par: action.exceptionnelle?.autorisePar ?? null,
        },
      });
      return;
    }
    case "deposer": {
      const campus = await lister<{ id: string }>("/campus");
      if (campus.length === 0) introuvable("Campus");
      await appelApi("/demandes", {
        methode: "POST",
        corps: {
          annee_universitaire: action.annee,
          campus_id: campus[0].id,
          type_chambre_souhaite: action.typeSouhaite.toUpperCase(),
          renouvellement: action.reprise,
          avec_caution: action.avecCaution,
        },
      });
      return;
    }
    case "soumettreQuitus":
      await appelApi("/quitus-semestriels", {
        methode: "POST",
        corps: {
          semestre: semestreVersApi(action.info.semestre),
          montant_declare: versMontant(action.info.montantDeclare),
          reference_versement: action.info.reference,
        },
      });
      return;
    case "deciderQuitus": {
      const e = etat.etudiants.find((x) => x.id === action.etudiantId);
      const uuid = e?.quitus === "soumis" ? e.quitusInfo?.uuid : undefined;
      if (!uuid) introuvable("Quitus");
      await appelApi(`/quitus-semestriels/${uuid}/validation`, {
        methode: "POST",
        corps: { decision: action.valide ? "VALIDER" : "REFUSER", motif: action.motif ?? null },
      });
      return;
    }
    case "delivrerAttestation":
      await appelApi("/attestations", { methode: "POST", corps: { etudiant_id: action.etudiantId, annee_concernee: action.annee } });
      return;
    case "validerPaiement": {
      const p = etat.paiements.find((x) => x.id === action.paiementId) ?? introuvable("Ã‰chÃ©ance");
      await appelApi("/paiements", {
        methode: "POST",
        corps: {
          etudiant_id: p.etudiantId,
          attribution_id: p.attributionUuid,
          type: p.nature === "loyer" ? "LOYER" : "CAUTION",
          montant: versMontant(action.montant),
          periode_concernee: p.periode ?? semestreVersApi(p.semestre),
          date_versement: action.date,
          reference_paiement: action.reference,
        },
      });
      return;
    }
    case "remettreCles": {
      const d = etat.demandes.find((x) => x.id === action.demandeId) ?? introuvable("Attribution");
      if (!d.attributionUuid) introuvable("Attribution");
      await appelApi(`/attributions/${d.attributionUuid}/etats-des-lieux`, {
        methode: "POST",
        corps: { type: "ENTREE", date_constat: maintenant(), observations: texteEdl(action.edl) },
      });
      return;
    }
    case "basculerMaintenance": {
      const c = etat.chambres.find((x) => x.id === action.chambreId) ?? introuvable("Chambre");
      await appelApi(`/chambres/${c.uuid}/maintenance`, { methode: "PATCH", corps: { en_maintenance: c.etat !== "maintenance" } });
      return;
    }
    case "analyserPasseport":
      await appelApi(`/attributions/${action.attributionUuid}/analyses-visuelles`, { methode: "POST", formulaire: action.formulaire });
      return;
    case "corrigerConstat": {
      const p = passeport(etat, action.passeportId);
      await appelApi(`/analyses-visuelles/${p.uuid}/constats/${encodeURIComponent(action.constatId)}`, {
        methode: "PATCH",
        corps: { decision: action.decision, motif: action.motif ?? null },
      });
      return;
    }
    case "verifierZone": {
      const p = passeport(etat, action.passeportId);
      await appelApi(`/analyses-visuelles/${p.uuid}/zones-verifiees`, {
        methode: "POST",
        corps: { zone: action.zone, paire: action.paire, motif: action.motif ?? null },
      });
      return;
    }
    case "reprendrePhotos": {
      // L'analyse est close cÃ´tÃ© API ; une nouvelle prise de photos devient possible.
      const p = passeport(etat, action.passeportId);
      await appelApi(`/analyses-visuelles/${p.uuid}/abandon`, { methode: "POST", corps: { motif: action.motif ?? null } });
      return;
    }
    case "envoyerPasseport": {
      // L'Ã©tat des lieux de sortie libÃ¨re la place ; la proposition part alors Ã  la DSG.
      const p = passeport(etat, action.passeportId);
      const a = etat.attributions.find((x) => x.uuid === p.attributionUuid) ?? introuvable("Attribution");
      if (a.sortieConstatee) return;
      const nouvelles = p.constats.filter((c) => c.statut === "NOUVELLE").length;
      await appelApi(`/attributions/${a.uuid}/etats-des-lieux`, {
        methode: "POST",
        corps: {
          type: "SORTIE",
          date_constat: maintenant(),
          observations: `Ã‰tat gÃ©nÃ©ral : ${nouvelles ? "dÃ©gradÃ©" : "bon"}. Passeport ${p.id} : ${nouvelles} dÃ©gradation(s) retenue(s).`,
        },
      });
      return;
    }
    case "deciderRetenue": {
      const p = passeport(etat, action.passeportId);
      const proposee = p.retenue ?? 0;
      await appelApi(`/analyses-visuelles/${p.uuid}/validation`, {
        methode: "POST",
        corps: {
          decision: "VALIDER",
          motif: action.motif ?? null,
          retenue_finale_fcfa: action.retenue === proposee ? null : versMontant(action.retenue),
        },
      });
      return;
    }
    case "annulerDemande": {
      const d = etat.demandes.find((x) => x.id === action.demandeId) ?? introuvable("Demande");
      await appelApi(`/demandes/${d.uuid}/annulation`, { methode: "POST", corps: { motif: action.motif ?? null } });
      return;
    }
    case "joindrePreuve": {
      const f = new FormData();
      f.append("fichier", action.fichier);
      await appelApi(`/quitus-semestriels/${action.quitusId}/preuve-paiement`, { methode: "POST", formulaire: f });
      return;
    }
    case "validerDossierConcierge":
      await appelApi(`/attributions/${action.attributionUuid}/validation-dossier`, { methode: "POST", corps: {} });
      return;
    case "ajouterPhotosEntree": {
      const f = new FormData();
      for (const photo of action.photos) f.append("photos", photo);
      await appelApi(`/attributions/${action.attributionUuid}/photos-entree`, { methode: "POST", formulaire: f });
      return;
    }
    case "marquerNotifsLues":
      await appelApi("/notifications/lues", { methode: "POST", corps: { ids: action.ids ?? null } });
      return;
  }
}

// --- Contexte React -------------------------------------------------------------------

interface ContexteValeur {
  etat: EtatApplication;
  /** ExÃ©cute l'action sur l'API puis recharge l'Ã©tat ; renvoie false en cas d'erreur (affichÃ©e). */
  dispatch: (action: Action) => Promise<boolean>;
  session: Session | null;
  pret: boolean;
  chargement: boolean;
  erreur: string | null;
  effacerErreur: () => void;
  signalerErreur: (e: unknown) => void;
  recharger: () => Promise<void>;
  connecter: (identifiant: string, motDePasse: string) => Promise<Session>;
  deconnecter: () => void;
  /** Demande Ã  prÃ©-sÃ©lectionner sur l'Ã©cran d'attribution (non persistÃ©e). */
  demandeCiblee: string | null;
  ciblerDemande: (id: string | null) => void;
}

const Contexte = createContext<ContexteValeur | null>(null);

function sessionDepuis(moi: MoiApi): Session {
  return {
    role: ROLES[moi.role],
    roleApi: moi.role,
    nom: `${moi.prenom} ${moi.nom}`,
    email: moi.email ?? "",
    identifiant: moi.identifiant ?? "",
    etudiantId: moi.role === "ETUDIANT" ? moi.id : undefined,
    moi,
  };
}

function messageErreur(e: unknown): string {
  if (e instanceof ErreurApi) return e.message;
  return "Une erreur inattendue est survenue.";
}

export function ResiGestProvider({ children }: { children: React.ReactNode }) {
  const [etat, setEtat] = useState<EtatApplication>(etatVide);
  const [session, setSession] = useState<Session | null>(null);
  const [pret, setPret] = useState(false);
  const [chargement, setChargement] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const [demandeCiblee, ciblerDemande] = useState<string | null>(null);
  const etatRef = useRef(etat);
  const sessionRef = useRef(session);

  useEffect(() => {
    etatRef.current = etat;
    sessionRef.current = session;
  }, [etat, session]);

  const deconnecter = useCallback(() => {
    enregistrerJeton(null);
    setSession(null);
    setEtat(etatVide());
    setErreur(null);
  }, []);

  const signalerErreur = useCallback(
    (e: unknown) => {
      if (e instanceof ErreurApi && e.statut === 401) deconnecter();
      setErreur(messageErreur(e));
    },
    [deconnecter],
  );

  const charger = useCallback(
    async (s: Session) => {
      setChargement(true);
      try {
        setEtat(await chargerEtat(s));
      } catch (e) {
        signalerErreur(e);
      } finally {
        setChargement(false);
      }
    },
    [signalerErreur],
  );

  const recharger = useCallback(async () => {
    if (sessionRef.current) await charger(sessionRef.current);
  }, [charger]);

  // Reprise de la session au chargement de la page (jeton conservÃ© dans le navigateur)
  useEffect(() => {
    let annule = false;
    (async () => {
      if (lireJeton()) {
        try {
          const s = sessionDepuis(await appelApi<MoiApi>("/auth/moi"));
          if (annule) return;
          setSession(s);
          await charger(s);
        } catch {
          enregistrerJeton(null);
        }
      }
      if (!annule) setPret(true);
    })();
    return () => {
      annule = true;
    };
  }, [charger]);

  const connecter = useCallback(
    async (identifiant: string, motDePasse: string) => {
      const jeton = await appelApi<{ access_token: string }>("/auth/connexion", {
        methode: "POST",
        corps: { identifiant, mot_de_passe: motDePasse },
      });
      enregistrerJeton(jeton.access_token);
      const s = sessionDepuis(await appelApi<MoiApi>("/auth/moi"));
      setErreur(null);
      sessionRef.current = s;
      setSession(s);
      await charger(s);
      return s;
    },
    [charger],
  );

  const dispatch = useCallback(
    async (action: Action) => {
      setErreur(null);
      try {
        await executer(action, etatRef.current);
        return true;
      } catch (e) {
        signalerErreur(e);
        return false;
      } finally {
        await recharger();
      }
    },
    [recharger, signalerErreur],
  );

  const effacerErreur = useCallback(() => setErreur(null), []);

  return (
    <Contexte.Provider
      value={{ etat, dispatch, session, pret, chargement, erreur, effacerErreur, signalerErreur, recharger, connecter, deconnecter, demandeCiblee, ciblerDemande }}
    >
      {children}
      {erreur && (
        <div className="toast toast-end z-50 print:hidden">
          <div role="alert" className="alert alert-error max-w-md">
            <span>{erreur}</span>
            <button className="btn btn-ghost btn-xs" onClick={effacerErreur} aria-label="Fermer">
              âœ•
            </button>
          </div>
        </div>
      )}
    </Contexte.Provider>
  );
}

export function useResiGest() {
  const ctx = useContext(Contexte);
  if (!ctx) throw new Error("useResiGest doit Ãªtre utilisÃ© dans <ResiGestProvider>");
  return ctx;
}

export function useEtudiant(id?: string) {
  const { etat } = useResiGest();
  return etat.etudiants.find((e) => e.id === id);
}

