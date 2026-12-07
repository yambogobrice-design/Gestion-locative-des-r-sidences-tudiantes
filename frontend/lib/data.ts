// Modèle de données et jeu de données fictif du pilote ResiGest.
// À remplacer par les appels à l'API backend lorsqu'elle sera disponible.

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
  | "rejetee";

export interface Batiment {
  code: string;
  genre: Sexe;
}

export interface Chambre {
  id: string; // ex. "B2-104"
  batiment: string;
  numero: string;
  type: TypeChambre;
  capacite: number;
  occupants: string[]; // identifiants étudiants
  etat: EtatChambre;
}

/** Quitus de début de semestre (US06, parcours corrigé) : versement déclaré par l'étudiant. */
export interface QuitusSemestre {
  semestre: string;
  reference: string;
  montantDeclare: number;
  /** Montant retrouvé sur le relevé bancaire lors du rapprochement par la comptabilité. */
  montantRapproche?: number;
  dateEnvoi: string;
  motif?: string;
  dateDecision?: string;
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
  historique: EvenementHistorique[];
}

export interface Paiement {
  id: string;
  etudiantId: string;
  nature: "loyer" | "caution";
  semestre: string;
  montant: number;
  statut: "en_attente" | "valide";
  recu?: string;
  datePaiement?: string;
  /** Date limite de paiement de l'échéance. */
  echeance?: string;
}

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
  /** Position relative (0 à 1) sur la photo de sortie. */
  bbox: { x: number; y: number; l: number; h: number };
  corrigeParConcierge?: boolean;
}

export interface Passeport {
  id: string;
  chambreId: string;
  etudiantId: string;
  dateAnalyse: string;
  caution: number;
  constats: Constat[];
  /** ANALYSE : chez le concierge ; PROPOSITION : envoyée à la DSG ; VALIDEE : retenue décidée. */
  statut: "ANALYSE" | "PROPOSITION" | "VALIDEE";
  decision?: { retenue: number; motif?: string; auteur: string; date: string };
  trace: EvenementHistorique[];
}

export interface EtatApplication {
  chambres: Chambre[];
  etudiants: Etudiant[];
  demandes: Demande[];
  paiements: Paiement[];
  etatsDesLieux: EtatDesLieux[];
  attestations: Attestation[];
  passeports: Passeport[];
  compteurRecu: number;
}

// Montants fictifs, à confirmer avec la DSG et la comptabilité.
// Loyers semestriels ; caution alignée sur le module IA (50 000 FCFA).
export const TARIFS = {
  loyer: { simple: 75000, double: 50000 } as Record<TypeChambre, number>,
  caution: 50000,
};

/** Versement semestriel attendu pour le quitus de début de semestre (fictif). */
export const MONTANT_QUITUS = 600000;

export const SEMESTRE_COURANT = "S1 2026-2027";
export const SEMESTRES = ["S1 2026-2027", "S2 2026-2027"];
export const ANNEE_COURANTE = "2026-2027";
export const ANNEES = ["2026-2027", "2027-2028"];
export const CAMPUS = "Ouagadougou";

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
  return c.statut === "NOUVELLE" ? BAREME[c.type][c.gravite] : 0;
}

export function retenueProposee(p: Passeport): number {
  return Math.min(p.caution, p.constats.reduce((s, c) => s + montantConstat(c), 0));
}

/** Simulation de l'analyse par vision : en attendant la route API du module ia/. */
export function analyserPhotos(chambreId: string): Constat[] {
  const graine = [...chambreId].reduce((s, ch) => s + ch.charCodeAt(0), 0);
  const modeles: Omit<Constat, "id">[] = [
    { zone: "mur_lit", type: "trou_casse", gravite: "LEGERE", confiance: 1, statut: "NOUVELLE", bbox: { x: 0.64, y: 0.35, l: 0.06, h: 0.08 } },
    { zone: "mur_lit", type: "tache", gravite: "MOYENNE", confiance: 0.8, statut: "NOUVELLE", bbox: { x: 0.28, y: 0.46, l: 0.1, h: 0.14 } },
    { zone: "porte", type: "rayure_fissure", gravite: "IMPORTANTE", confiance: 1, statut: "NOUVELLE", bbox: { x: 0.33, y: 0.36, l: 0.32, h: 0.12 } },
    { zone: "porte", type: "tache", gravite: "LEGERE", confiance: 0.45, statut: "A_VERIFIER", bbox: { x: 0.6, y: 0.65, l: 0.1, h: 0.1 } },
    { zone: "bureau", type: "rayure_fissure", gravite: "LEGERE", confiance: 0.55, statut: "A_VERIFIER", bbox: { x: 0.2, y: 0.4, l: 0.25, h: 0.08 } },
    { zone: "armoire", type: "autre", gravite: "MOYENNE", confiance: 0.9, statut: "PREEXISTANT", bbox: { x: 0.5, y: 0.25, l: 0.15, h: 0.2 } },
  ];
  return modeles
    .filter((_, i) => (graine + i) % 5 !== 0)
    .map((m, i) => ({ ...m, id: `${m.zone}-${String(i + 1).padStart(2, "0")}` }));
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
};

export const TONS_STATUT: Record<StatutDemande, string> = {
  soumise: "badge-warning badge-soft",
  en_instruction: "badge-info badge-soft",
  validee: "badge-success badge-soft",
  liste_attente: "badge-neutral badge-soft",
  attribuee: "badge-primary",
  rejetee: "badge-error badge-soft",
};

export const LIBELLES_QUITUS: Record<StatutQuitus, string> = {
  non_soumis: "Non envoyé",
  soumis: "En attente",
  valide: "Validé",
  rejete: "Refusé",
};

export const COMPTES_DEMO: {
  identifiant: string;
  email: string;
  role: Role;
  nom: string;
  libelle: string;
  etudiantId?: string;
}[] = [
  { identifiant: "dsg", email: "dsg@2ie.edu", role: "dsg", nom: "Salif Compaoré", libelle: "Gestionnaire DSG" },
  { identifiant: "2iE-24-0312", email: "awa.ouedraogo@2ie.edu", role: "etudiant", nom: "Awa Ouédraogo", libelle: "Étudiant", etudiantId: "E006" },
  { identifiant: "concierge", email: "concierge@2ie.edu", role: "concierge", nom: "Adama Kiemtoré", libelle: "Concierge" },
  { identifiant: "comptable", email: "comptable@2ie.edu", role: "comptable", nom: "Service comptable", libelle: "Comptable" },
];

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

function genererChambres(): Chambre[] {
  const chambres: Chambre[] = [];
  for (const b of BATIMENTS) {
    for (const etage of [1, 2]) {
      for (let n = 1; n <= 6; n++) {
        const type: TypeChambre = n <= 4 ? "double" : "simple";
        const numero = `${etage}0${n}`;
        chambres.push({
          id: `${b.code}-${numero}`,
          batiment: b.code,
          numero,
          type,
          capacite: type === "double" ? 2 : 1,
          occupants: [],
          etat: "disponible",
        });
      }
    }
  }
  return chambres;
}

const PRENOMS_M = ["Issa", "Boris", "Moussa", "Yacouba", "Kevin", "Ibrahim", "Arnaud", "Salif"];
const PRENOMS_F = ["Awa", "Mariam", "Fatou", "Clarisse", "Aïcha", "Nadège", "Rokia", "Estelle"];
const NOMS = ["Ouédraogo", "Sawadogo", "Kaboré", "Traoré", "Zongo", "Compaoré", "Diallo", "Konaté", "Ilboudo", "Kiemtoré"];
const FILIERES = ["Génie civil", "Informatique et IA", "Eau et assainissement", "Énergie", "Mines et géologie"];

export function etatInitial(): EtatApplication {
  const chambres = genererChambres();
  const etudiants: Etudiant[] = [];

  chambres.find((c) => c.id === "B4-206")!.etat = "maintenance";
  chambres.find((c) => c.id === "B11-104")!.etat = "maintenance";

  // Résidents déjà logés : résidences presque pleines (situation décrite par la DSG).
  // Chambres simples garçons toutes occupées, sauf B3-105 libérée pour une reprise.
  const nbOccupants = (c: Chambre, k: number): number => {
    if (c.etat === "maintenance" || c.id === "B3-105") return 0;
    if (c.type === "double") return k === 8 ? 0 : k === 3 ? 1 : 2;
    return genreBatiment(c.batiment) === "F" && k === 11 ? 0 : 1;
  };
  let n = 0;
  chambres.forEach((c, index) => {
    const sexe = genreBatiment(c.batiment);
    for (let p = 0; p < nbOccupants(c, index % 12); p++) {
      const prenom = (sexe === "M" ? PRENOMS_M : PRENOMS_F)[n % 8];
      const id = `R${String(n + 1).padStart(3, "0")}`;
      etudiants.push({
        id,
        matricule: `2iE-${n % 2 ? "23" : "24"}-${String(1100 + n * 7).padStart(4, "0")}`,
        nom: NOMS[(n * 7) % NOMS.length],
        prenom,
        sexe,
        filiere: FILIERES[n % FILIERES.length],
        email: `${prenom.toLowerCase()}.r${n}@2ie.edu`,
        telephone: `+226 70 ${String(10 + (n % 90)).padStart(2, "0")} 45 ${String(10 + ((n * 3) % 90)).padStart(2, "0")}`,
        autorisationAcces: true,
        quitus: "valide",
      });
      c.occupants.push(id);
      n++;
    }
  });

  // Demandeurs
  const q = (reference: string, montantDeclare: number, montantRapproche: number | undefined, dateEnvoi: string): QuitusSemestre => ({
    semestre: SEMESTRE_COURANT,
    reference,
    montantDeclare,
    montantRapproche,
    dateEnvoi,
  });
  const demandeurs: Omit<Etudiant, "id" | "email" | "telephone">[] = [
    { matricule: "2iE-24-0418", nom: "Sawadogo", prenom: "Issa", sexe: "M", filiere: "Informatique et IA", autorisationAcces: true, quitus: "valide", quitusInfo: q("BOA-771204", MONTANT_QUITUS, MONTANT_QUITUS, "2026-11-10") },
    { matricule: "2iE-24-0291", nom: "Kaboré", prenom: "Mariam", sexe: "F", filiere: "Génie civil", autorisationAcces: true, quitus: "valide", quitusInfo: q("CORIS-40871", MONTANT_QUITUS, MONTANT_QUITUS, "2026-11-12") },
    { matricule: "2iE-24-0519", nom: "Traoré", prenom: "Moussa", sexe: "M", filiere: "Énergie", autorisationAcces: true, quitus: "soumis", quitusInfo: q("BOA-778120", MONTANT_QUITUS, 450000, "2026-11-25") },
    { matricule: "2iE-24-0577", nom: "Zongo", prenom: "Clarisse", sexe: "F", filiere: "Eau et assainissement", autorisationAcces: false, quitus: "soumis", quitusInfo: q("UBA-220931", MONTANT_QUITUS, MONTANT_QUITUS, "2026-11-27") },
    { matricule: "2iE-23-0990", nom: "Diallo", prenom: "Ibrahim", sexe: "M", filiere: "Mines et géologie", autorisationAcces: true, quitus: "valide", quitusInfo: q("SGBF-10442", MONTANT_QUITUS, MONTANT_QUITUS, "2026-11-08") },
    { matricule: "2iE-24-0312", nom: "Ouédraogo", prenom: "Awa", sexe: "F", filiere: "Informatique et IA", autorisationAcces: true, quitus: "valide", quitusInfo: q("BOA-775530", MONTANT_QUITUS, MONTANT_QUITUS, "2026-11-05") },
    { matricule: "2iE-24-0436", nom: "Konaté", prenom: "Salif", sexe: "M", filiere: "Génie civil", autorisationAcces: true, quitus: "valide", quitusInfo: q("CORIS-55102", MONTANT_QUITUS, MONTANT_QUITUS, "2026-11-15") },
    // Anciens étudiants (attestations US12)
    { matricule: "2iE-22-0187", nom: "Ilboudo", prenom: "Rokia", sexe: "F", filiere: "Énergie", autorisationAcces: true, quitus: "valide", ancien: true },
    { matricule: "2iE-22-0243", nom: "Kiemtoré", prenom: "Boris", sexe: "M", filiere: "Génie civil", autorisationAcces: true, quitus: "valide", ancien: true },
  ];
  demandeurs.forEach((d, i) => {
    const id = d.ancien ? `A${String(i - 6).padStart(3, "0")}` : `E${String(i + 1).padStart(3, "0")}`;
    etudiants.push({ ...d, id, email: `${d.prenom.toLowerCase()}.${d.nom.toLowerCase()}@2ie.edu`, telephone: `+226 76 ${20 + i} 11 ${40 + i}` });
  });

  const h = (date: string, action: string, auteur: string): EvenementHistorique => ({ date, action, auteur });
  const base = { annee: ANNEE_COURANTE, avecCaution: true, pieces: { autorisationAcces: true, copiePaiement: true } };
  const demandes: Demande[] = [
    {
      ...base, id: "DEM-2026-0131", etudiantId: "E001", typeSouhaite: "double", dateDepot: "2026-11-24", reprise: false, statut: "soumise",
      historique: [h("2026-11-24", "Demande déposée", "Issa Sawadogo")],
    },
    {
      ...base, id: "DEM-2026-0135", etudiantId: "E002", typeSouhaite: "simple", dateDepot: "2026-11-25", reprise: false, statut: "en_instruction",
      commentaire: "Je souhaite être proche de la bibliothèque si possible.",
      historique: [h("2026-11-25", "Demande déposée", "Mariam Kaboré"), h("2026-11-27", "Instruction ouverte", "Salif Compaoré")],
    },
    {
      ...base, id: "DEM-2026-0138", etudiantId: "E003", typeSouhaite: "double", dateDepot: "2026-11-26", reprise: false,
      pieces: { autorisationAcces: true, copiePaiement: false }, statut: "soumise",
      historique: [h("2026-11-26", "Demande déposée", "Moussa Traoré")],
    },
    {
      ...base, id: "DEM-2026-0140", etudiantId: "E004", typeSouhaite: "double", dateDepot: "2026-11-27", reprise: false,
      pieces: { autorisationAcces: false, copiePaiement: true }, statut: "soumise",
      historique: [h("2026-11-27", "Demande déposée", "Clarisse Zongo")],
    },
    {
      ...base, id: "DEM-2026-0127", etudiantId: "E005", typeSouhaite: "simple", dateDepot: "2026-11-20", reprise: true, chambreReprise: "B3-105", avecCaution: false,
      statut: "validee", commentaire: "Reprise de ma chambre de l'an dernier (B3-105).",
      historique: [h("2026-11-20", "Demande déposée (renouvellement)", "Ibrahim Diallo"), h("2026-11-22", "Demande validée", "Salif Compaoré")],
    },
    {
      ...base, id: "DEM-2026-0142", etudiantId: "E006", typeSouhaite: "double", dateDepot: "2026-11-18", reprise: false, statut: "validee",
      historique: [h("2026-11-18", "Demande déposée", "Awa Ouédraogo"), h("2026-11-21", "Demande validée", "Salif Compaoré")],
    },
    {
      ...base, id: "DEM-2026-0144", etudiantId: "E007", typeSouhaite: "simple", dateDepot: "2026-11-28", reprise: false,
      statut: "liste_attente", motif: "Toutes les chambres simples des bâtiments garçons sont occupées.",
      historique: [h("2026-11-28", "Demande déposée", "Salif Konaté"), h("2026-11-30", "Mise en liste d'attente", "Salif Compaoré")],
    },
  ];

  // Échéances de loyer du semestre pour les résidents : environ une sur quatre reste impayée.
  const echeances = ["2026-11-05", "2026-11-10", "2026-11-20", "2026-12-15"];
  const paiements: Paiement[] = etudiants
    .filter((e) => e.id.startsWith("R"))
    .map((e, i) => {
      const ch = chambres.find((c) => c.occupants.includes(e.id));
      const valide = i % 4 !== 0;
      return {
        id: `PAY-${String(i + 1).padStart(3, "0")}`,
        etudiantId: e.id,
        nature: "loyer" as const,
        semestre: SEMESTRE_COURANT,
        montant: TARIFS.loyer[ch?.type ?? "double"],
        statut: valide ? ("valide" as const) : ("en_attente" as const),
        recu: valide ? `REC-2026-${String(i + 1).padStart(4, "0")}` : undefined,
        datePaiement: valide ? "2026-10-05" : undefined,
        echeance: echeances[Math.floor(i / 4) % 4],
      };
    });
  // Anciens étudiants : Rokia est à jour, Boris doit encore un loyer.
  paiements.push(
    { id: "PAY-A1-L", etudiantId: "A001", nature: "loyer", semestre: "S2 2025-2026", montant: 50000, statut: "valide", recu: "REC-2026-0050", datePaiement: "2026-03-02", echeance: "2026-03-05" },
    { id: "PAY-A1-C", etudiantId: "A001", nature: "caution", semestre: "S1 2025-2026", montant: TARIFS.caution, statut: "valide", recu: "REC-2025-0311", datePaiement: "2025-10-01" },
    { id: "PAY-A2-L", etudiantId: "A002", nature: "loyer", semestre: "S2 2025-2026", montant: 75000, statut: "en_attente", echeance: "2026-03-05" },
  );

  // Proposition de retenue issue d'un passeport de sortie (ancienne résidente de B10-203)
  const constatsDemo: Constat[] = [
    { id: "mur_lit-01", zone: "mur_lit", type: "trou_casse", gravite: "LEGERE", confiance: 1, statut: "NOUVELLE", bbox: { x: 0.64, y: 0.35, l: 0.06, h: 0.08 } },
    { id: "mur_lit-02", zone: "mur_lit", type: "tache", gravite: "MOYENNE", confiance: 0.8, statut: "NOUVELLE", bbox: { x: 0.28, y: 0.46, l: 0.1, h: 0.14 } },
    { id: "porte-01", zone: "porte", type: "rayure_fissure", gravite: "IMPORTANTE", confiance: 1, statut: "NOUVELLE", bbox: { x: 0.33, y: 0.36, l: 0.32, h: 0.12 } },
    { id: "porte-02", zone: "porte", type: "tache", gravite: "LEGERE", confiance: 0.45, statut: "REJETE", corrigeParConcierge: true, bbox: { x: 0.6, y: 0.65, l: 0.1, h: 0.1 } },
    { id: "armoire-01", zone: "armoire", type: "autre", gravite: "MOYENNE", confiance: 0.9, statut: "PREEXISTANT", bbox: { x: 0.5, y: 0.25, l: 0.15, h: 0.2 } },
  ];
  const passeports: Passeport[] = [
    {
      id: "PAS-2026-0007",
      chambreId: "B10-203",
      etudiantId: "A001",
      dateAnalyse: "2026-12-02",
      caution: TARIFS.caution,
      constats: constatsDemo,
      statut: "PROPOSITION",
      trace: [
        h("2026-12-02", "QR de la chambre B10-203 scanné, photos de sortie analysées (cv-diff-0.1)", "Adama Kiemtoré"),
        h("2026-12-02", "Constat porte-02 écarté : reflet sur la peinture", "Adama Kiemtoré"),
        h("2026-12-02", "Proposition envoyée à la DSG", "Adama Kiemtoré"),
      ],
    },
  ];

  return { chambres, etudiants, demandes, paiements, etatsDesLieux: [], attestations: [], passeports, compteurRecu: 100 };
}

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
