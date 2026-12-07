// Modèle de données des écrans ResiGest. Les données viennent de l'API backend :
// lib/store.tsx les charge selon le profil connecté et les convertit dans ces types.

export type Role = "etudiant" | "dsg" | "concierge" | "comptable";
export type Sexe = "M" | "F";
export type TypeChambre = "simple" | "double";
export type EtatChambre = "disponible" | "maintenance";
export type StatutQuitus = "non_soumis" | "soumis" | "valide" | "rejete";

export type StatutDemande =
  | "soumise"
  | "en_instruction"
  | "validee"
  | "liste_attente"
  | "attribuee"
  | "rejetee"
  | "annulee";

export interface Batiment {
  code: string;
  genre: Sexe;
}

export interface Chambre {
  id: string; // ex. "B2-104"
  /** Identifiant de la chambre dans l'API. */
  uuid?: string;
  /** Loyer d'un semestre (loyer mensuel × 6), tel que facturé par l'API. */
  loyerSemestre?: number;
  batiment: string;
  numero: string;
  type: TypeChambre;
  capacite: number;
  occupants: string[]; // identifiants étudiants
  etat: EtatChambre;
}

/** Quitus de début de semestre (US06, parcours corrigé) : versement déclaré par l'étudiant. */
export interface QuitusSemestre {
  /** Identifiant du quitus dans l'API. */
  uuid?: string;
  semestre: string;
  reference: string;
  montantDeclare: number;
  /** Montant retrouvé sur le relevé bancaire lors du rapprochement par la comptabilité. */
  montantRapproche?: number;
  dateEnvoi: string;
  motif?: string;
  dateDecision?: string;
  /** Une pièce justificative (reçu) a été jointe au quitus. */
  preuveDisponible?: boolean;
}

export interface Etudiant {
  id: string;
  matricule: string;
  nom: string;
  prenom: string;
  sexe: Sexe;
  filiere: string;
  email: string;
  telephone: string;
  autorisationAcces: boolean;
  quitus: StatutQuitus;
  quitusInfo?: QuitusSemestre;
  /** Ancien étudiant (n'occupe plus de chambre), pour les attestations US12. */
  ancien?: boolean;
}

export interface EvenementHistorique {
  date: string;
  action: string;
  auteur: string;
}

export interface AttributionExceptionnelle {
  debut: string;
  fin: string;
  autorisePar: string;
}

export interface Demande {
  id: string;
  /** Identifiants de la demande et de son attribution dans l'API. */
  uuid?: string;
  attributionUuid?: string;
  etudiantId: string;
  annee: string;
  avecCaution: boolean;
  typeSouhaite: TypeChambre;
  dateDepot: string;
  reprise: boolean; // renouvellement : reconduction de son logement actuel
  chambreReprise?: string;
  pieces: { autorisationAcces: boolean; copiePaiement: boolean };
  commentaire?: string;
  statut: StatutDemande;
  motif?: string;
  chambreId?: string;
  exceptionnelle?: AttributionExceptionnelle;
  clesRemises?: boolean;
  /** Dossier d'entrée validé par le concierge (concierge et DSG). */
  dossierValide?: boolean;
  historique: EvenementHistorique[];
}

export interface Paiement {
  id: string;
  etudiantId: string;
  nature: "loyer" | "caution";
  semestre: string;
  montant: number;
  /** Reste à verser (versements partiels) ; égal au montant tant que rien n'est versé. */
  reste?: number;
  attributionUuid?: string;
  chambre?: string;
  /** Période au format de l'API (ex. 2026-2027-S1). */
  periode?: string;
  statut: "en_attente" | "valide";
  recu?: string;
  datePaiement?: string;
  /** Date du dernier versement, celui du reçu (renseignée aussi pour un versement partiel). */
  dateDernierVersement?: string;
  /** Date limite de paiement de l'échéance. */
  echeance?: string;
}

/** Reste à verser sur une échéance (0 une fois réglée). */
export const resteAPayer = (p: Paiement) => (p.statut === "valide" ? 0 : (p.reste ?? p.montant));

/** Montant déjà versé sur une échéance, versements partiels compris. */
export const montantVerse = (p: Paiement) => p.montant - resteAPayer(p);

export interface Attestation {
  id: string; // numéro d'attestation
  etudiantId: string;
  annee: string;
  date: string;
  auteur: string;
}

export interface EtatDesLieux {
  id: string;
  chambreId: string;
  etudiantId: string;
  type: "entree" | "sortie";
  date: string;
  etat: "bon" | "moyen" | "degrade";
  observations: string;
}

// ---- Passeport intelligent de chambre (US13) : mêmes statuts que le module ia/passeport_chambre
export type StatutConstat = "NOUVELLE" | "A_VERIFIER" | "PREEXISTANT" | "DOUBLON" | "REJETE";
export type TypeDegat = "tache" | "rayure_fissure" | "trou_casse" | "autre";
export type Gravite = "LEGERE" | "MOYENNE" | "IMPORTANTE";

export interface Constat {
  id: string;
  zone: string;
  type: TypeDegat;
  gravite: Gravite;
  confiance: number;
  statut: StatutConstat;
  /** Position relative (0 à 1) sur la photo de sortie ; absente pour un ajout du concierge. */
  bbox?: { x: number; y: number; l: number; h: number };
  corrigeParConcierge?: boolean;
  /** Montant calculé par l'API (barème de la DSG) ; à défaut, barème local. */
  montant?: number;
  /** Numéro de la paire de photos analysée. */
  paire?: number;
  /** Motif d'un constat écarté. */
  motif?: string;
}

/** Zone ou constat à contrôler sur place avant l'envoi à la DSG. */
export interface PointAVerifier {
  niveau: "ZONE" | "CONSTAT";
  zone: string;
  paire?: number;
  constatId?: string;
  detail: string;
}

export interface Passeport {
  id: string;
  /** Identifiants de l'analyse et de l'attribution dans l'API. */
  uuid?: string;
  attributionUuid?: string;
  chambreId: string;
  etudiantId: string;
  dateAnalyse: string;
  caution: number;
  constats: Constat[];
  /** ANALYSE : chez le concierge ; PROPOSITION : envoyée à la DSG ; VALIDEE : retenue décidée. */
  statut: "ANALYSE" | "PROPOSITION" | "VALIDEE";
  decision?: { retenue: number; motif?: string; auteur: string; date: string };
  trace: EvenementHistorique[];
  /** Retenue proposée par l'API (plafonnée à la caution). */
  retenue?: number;
  pointsAVerifier?: PointAVerifier[];
  avertissements?: string[];
}

/** Attribution d'une chambre, telle que la lisent le concierge et la DSG. */
export interface AttributionResume {
  uuid: string;
  demandeId: string;
  etudiantId: string;
  chambreId: string;
  date: string;
  clesRemises: boolean;
  sortieConstatee: boolean;
  /** Dossier d'entrée validé par le concierge. */
  dossierValide?: boolean;
}

/** Notification destinée au profil connecté (cloche, marquage lu). */
export interface Notification {
  id: string;
  type: string;
  message: string;
  entite_id: string | null;
  lu: boolean;
  cree_le: string;
}

export interface EtatApplication {
  chambres: Chambre[];
  etudiants: Etudiant[];
  demandes: Demande[];
  paiements: Paiement[];
  etatsDesLieux: EtatDesLieux[];
  attestations: Attestation[];
  passeports: Passeport[];
  attributions: AttributionResume[];
  notifications: Notification[];
}

export function etatVide(): EtatApplication {
  return { chambres: [], etudiants: [], demandes: [], paiements: [], etatsDesLieux: [], attestations: [], passeports: [], attributions: [], notifications: [] };
}

// Montants fictifs, à confirmer avec la DSG et la comptabilité.
// Loyers semestriels (loyer mensuel × 6 dans le jeu de démonstration du backend) ;
// caution alignée sur le module IA (50 000 FCFA). L'écran d'une chambre affiche son loyer réel.
export const TARIFS = {
  loyer: { simple: 75000, double: 48000 } as Record<TypeChambre, number>,
  caution: 50000,
};

/** Versement semestriel attendu pour le quitus de début de semestre (fictif). */
export const MONTANT_QUITUS = 600000;

export const SEMESTRE_COURANT = "S1 2026-2027";
export const SEMESTRES = ["S1 2026-2027", "S2 2026-2027"];
export const ANNEE_COURANTE = "2026-2027";
export const ANNEES = ["2026-2027", "2027-2028"];
export const CAMPUS = "Ouagadougou";

/** « S1 2026-2027 » (écrans) vers « 2026-2027-S1 » (API). */
export function semestreVersApi(s: string): string {
  const [sem, annee] = s.split(" ");
  return `${annee}-${sem}`;
}

/** « 2026-2027-S1 » (API) vers « S1 2026-2027 » (écrans). */
export function semestreDepuisApi(s: string): string {
  return /^\d{4}-\d{4}-S[12]$/.test(s) ? `${s.slice(10)} ${s.slice(0, 9)}` : s;
}

// Barème FICTIF de démonstration (ia/passeport_chambre/bareme_fictif.json)
export const BAREME: Record<TypeDegat, Record<Gravite, number>> = {
  tache: { LEGERE: 2500, MOYENNE: 5000, IMPORTANTE: 10000 },
  rayure_fissure: { LEGERE: 3000, MOYENNE: 7500, IMPORTANTE: 15000 },
  trou_casse: { LEGERE: 5000, MOYENNE: 12500, IMPORTANTE: 25000 },
  autre: { LEGERE: 2500, MOYENNE: 5000, IMPORTANTE: 10000 },
};

export const ZONES: Record<string, string> = {
  mur_lit: "Mur côté lit",
  bureau: "Bureau",
  porte: "Porte",
  armoire: "Armoire",
  fenetre: "Fenêtre",
  sol: "Sol",
  salle_eau: "Salle d'eau",
};

export const LIBELLES_DEGAT: Record<TypeDegat, string> = {
  tache: "Tache",
  rayure_fissure: "Rayure / fissure",
  trou_casse: "Trou / casse",
  autre: "Autre",
};

export const LIBELLES_GRAVITE: Record<Gravite, string> = { LEGERE: "Légère", MOYENNE: "Moyenne", IMPORTANTE: "Importante" };

export const LIBELLES_CONSTAT: Record<StatutConstat, [string, string]> = {
  NOUVELLE: ["Nouvelle", "badge-error"],
  A_VERIFIER: ["À vérifier", "badge-warning"],
  PREEXISTANT: ["Préexistant", "badge-info"],
  DOUBLON: ["Doublon", "badge-neutral"],
  REJETE: ["Écarté", "badge-neutral"],
};

/** Seul un constat NOUVELLE est facturé (règle du module IA). */
export function montantConstat(c: Constat): number {
  if (c.statut !== "NOUVELLE") return 0;
  return c.montant ?? BAREME[c.type]?.[c.gravite] ?? 0;
}

export function retenueProposee(p: Passeport): number {
  return p.retenue ?? Math.min(p.caution, p.constats.reduce((s, c) => s + montantConstat(c), 0));
}

export const BATIMENTS: Batiment[] = [
  { code: "B2", genre: "M" },
  { code: "B3", genre: "M" },
  { code: "B4", genre: "M" },
  { code: "B5", genre: "M" },
  { code: "B10", genre: "F" },
  { code: "B11", genre: "F" },
];

export const LIBELLES_STATUT: Record<StatutDemande, string> = {
  soumise: "En attente",
  en_instruction: "En instruction",
  validee: "Validée",
  liste_attente: "Liste d'attente",
  attribuee: "Attribuée",
  rejetee: "Rejetée",
  annulee: "Annulée",
};

export const TONS_STATUT: Record<StatutDemande, string> = {
  soumise: "badge-warning badge-soft",
  en_instruction: "badge-info badge-soft",
  validee: "badge-success badge-soft",
  liste_attente: "badge-neutral badge-soft",
  attribuee: "badge-primary",
  rejetee: "badge-error badge-soft",
  annulee: "badge-neutral badge-soft",
};

export const LIBELLES_QUITUS: Record<StatutQuitus, string> = {
  non_soumis: "Non envoyé",
  soumis: "En attente",
  valide: "Validé",
  rejete: "Refusé",
};

/** Comptes du jeu de démonstration du backend (scripts/seed_demo.py). */
export const COMPTES_DEMO: { identifiant: string; libelle: string }[] = [
  { identifiant: "gestion", libelle: "Gestionnaire DSG" },
  { identifiant: "etudiant1", libelle: "Étudiant (etudiant1 à etudiant8)" },
  { identifiant: "concierge", libelle: "Concierge" },
  { identifiant: "compta", libelle: "Comptable" },
];
export const MOT_DE_PASSE_DEMO = "Password123!";

export const LIBELLES_ROLE: Record<Role, string> = {
  dsg: "Gestionnaire DSG",
  etudiant: "Étudiant",
  concierge: "Concierge",
  comptable: "Comptable",
};

export const ACCUEIL_ROLE: Record<Role, string> = {
  dsg: "/DSG",
  etudiant: "/Etudiants",
  concierge: "/Concierge",
  comptable: "/Comptable",
};

export function genreBatiment(code: string): Sexe {
  return BATIMENTS.find((b) => b.code === code)?.genre ?? "M";
}

export function placesLibres(c: Chambre): number {
  return c.etat === "maintenance" ? 0 : c.capacite - c.occupants.length;
}

export function formatFCFA(n: number): string {
  return `${n.toLocaleString("fr-FR")} FCFA`;
}

export function formatDate(iso: string): string {
  const [y, m, d] = iso.slice(0, 10).split("-");
  return `${d}/${m}/${y}`;
}

export function aujourdhui(): string {
  return new Date().toISOString().slice(0, 10);
}

export function ajouterJours(iso: string, n: number): string {
  const d = new Date(iso + "T12:00:00");
  d.setDate(d.getDate() + n);
  return d.toISOString().slice(0, 10);
}

export function nomComplet(e?: { prenom: string; nom: string }): string {
  return e ? `${e.prenom} ${e.nom}` : "—";
}
