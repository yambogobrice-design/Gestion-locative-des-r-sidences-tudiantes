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
  quitusReference?: string;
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
  typeSouhaite: TypeChambre;
  dateDepot: string;
  reprise: boolean; // reprise de sa chambre : pas de caution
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

export interface EtatApplication {
  chambres: Chambre[];
  etudiants: Etudiant[];
  demandes: Demande[];
  paiements: Paiement[];
  etatsDesLieux: EtatDesLieux[];
  compteurRecu: number;
}

// Montants fictifs, à confirmer avec la DSG et la comptabilité.
export const TARIFS = {
  loyer: { simple: 75000, double: 50000 } as Record<TypeChambre, number>,
  caution: 25000,
};

export const SEMESTRE_COURANT = "S1 2026-2027";

export const BATIMENTS: Batiment[] = [
  { code: "B2", genre: "M" },
  { code: "B3", genre: "M" },
  { code: "B4", genre: "M" },
  { code: "B5", genre: "M" },
  { code: "B10", genre: "F" },
  { code: "B11", genre: "F" },
];

export const LIBELLES_STATUT: Record<StatutDemande, string> = {
  soumise: "Soumise",
  en_instruction: "En instruction",
  validee: "Validée",
  liste_attente: "Liste d'attente",
  attribuee: "Attribuée",
  rejetee: "Rejetée",
};

export const TONS_STATUT: Record<StatutDemande, string> = {
  soumise: "badge-info",
  en_instruction: "badge-warning",
  validee: "badge-primary",
  liste_attente: "badge-neutral",
  attribuee: "badge-success",
  rejetee: "badge-error",
};

export const COMPTES_DEMO: {
  email: string;
  motDePasse: string;
  role: Role;
  nom: string;
  libelle: string;
  etudiantId?: string;
}[] = [
  { email: "dsg@2ie.edu", motDePasse: "resigest", role: "dsg", nom: "Gestionnaire DSG", libelle: "Gestionnaire DSG" },
  { email: "etudiant@2ie.edu", motDePasse: "resigest", role: "etudiant", nom: "Awa Ouédraogo", libelle: "Étudiant", etudiantId: "E006" },
  { email: "concierge@2ie.edu", motDePasse: "resigest", role: "concierge", nom: "Concierge Ouaga", libelle: "Concierge" },
  { email: "comptable@2ie.edu", motDePasse: "resigest", role: "comptable", nom: "Service comptable", libelle: "Comptable" },
];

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
        matricule: `2iE-${20250100 + n}`,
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
  const demandeurs: Omit<Etudiant, "id" | "email" | "telephone">[] = [
    { matricule: "2iE-20260012", nom: "Sawadogo", prenom: "Issa", sexe: "M", filiere: "Informatique et IA", autorisationAcces: true, quitus: "valide" },
    { matricule: "2iE-20260047", nom: "Kaboré", prenom: "Mariam", sexe: "F", filiere: "Génie civil", autorisationAcces: true, quitus: "valide" },
    { matricule: "2iE-20260031", nom: "Traoré", prenom: "Moussa", sexe: "M", filiere: "Énergie", autorisationAcces: true, quitus: "soumis", quitusReference: "BOA-778120" },
    { matricule: "2iE-20260058", nom: "Zongo", prenom: "Clarisse", sexe: "F", filiere: "Eau et assainissement", autorisationAcces: false, quitus: "non_soumis" },
    { matricule: "2iE-20250990", nom: "Diallo", prenom: "Ibrahim", sexe: "M", filiere: "Mines et géologie", autorisationAcces: true, quitus: "valide" },
    { matricule: "2iE-20260063", nom: "Ouédraogo", prenom: "Awa", sexe: "F", filiere: "Informatique et IA", autorisationAcces: true, quitus: "valide" },
    { matricule: "2iE-20260071", nom: "Konaté", prenom: "Salif", sexe: "M", filiere: "Génie civil", autorisationAcces: true, quitus: "valide", quitusReference: "CORIS-55102" },
  ];
  demandeurs.forEach((d, i) => {
    const id = `E${String(i + 1).padStart(3, "0")}`;
    etudiants.push({ ...d, id, email: `${d.prenom.toLowerCase()}.${d.nom.toLowerCase()}@2ie.edu`, telephone: `+226 76 ${20 + i} 11 ${40 + i}` });
  });

  const h = (date: string, action: string, auteur: string): EvenementHistorique => ({ date, action, auteur });
  const demandes: Demande[] = [
    {
      id: "DEM-2026-001", etudiantId: "E001", typeSouhaite: "double", dateDepot: "2026-11-24", reprise: false,
      pieces: { autorisationAcces: true, copiePaiement: true }, statut: "soumise",
      historique: [h("2026-11-24", "Demande déposée", "Issa Sawadogo")],
    },
    {
      id: "DEM-2026-002", etudiantId: "E002", typeSouhaite: "simple", dateDepot: "2026-11-25", reprise: false,
      pieces: { autorisationAcces: true, copiePaiement: true }, statut: "en_instruction",
      commentaire: "Je souhaite être proche de la bibliothèque si possible.",
      historique: [h("2026-11-25", "Demande déposée", "Mariam Kaboré"), h("2026-11-27", "Instruction ouverte", "Gestionnaire DSG")],
    },
    {
      id: "DEM-2026-003", etudiantId: "E003", typeSouhaite: "double", dateDepot: "2026-11-26", reprise: false,
      pieces: { autorisationAcces: true, copiePaiement: false }, statut: "soumise",
      historique: [h("2026-11-26", "Demande déposée", "Moussa Traoré")],
    },
    {
      id: "DEM-2026-004", etudiantId: "E004", typeSouhaite: "double", dateDepot: "2026-11-27", reprise: false,
      pieces: { autorisationAcces: false, copiePaiement: true }, statut: "soumise",
      historique: [h("2026-11-27", "Demande déposée", "Clarisse Zongo")],
    },
    {
      id: "DEM-2026-005", etudiantId: "E005", typeSouhaite: "simple", dateDepot: "2026-11-20", reprise: true, chambreReprise: "B3-105",
      pieces: { autorisationAcces: true, copiePaiement: true }, statut: "validee",
      commentaire: "Reprise de ma chambre de l'an dernier (B3-105).",
      historique: [h("2026-11-20", "Demande déposée (reprise)", "Ibrahim Diallo"), h("2026-11-22", "Demande validée", "Gestionnaire DSG")],
    },
    {
      id: "DEM-2026-006", etudiantId: "E007", typeSouhaite: "simple", dateDepot: "2026-11-28", reprise: false,
      pieces: { autorisationAcces: true, copiePaiement: true }, statut: "liste_attente", motif: "Toutes les chambres simples des bâtiments garçons sont occupées.",
      historique: [h("2026-11-28", "Demande déposée", "Salif Konaté"), h("2026-11-30", "Mise en liste d'attente", "Gestionnaire DSG")],
    },
  ];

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
      };
    });

  return { chambres, etudiants, demandes, paiements, etatsDesLieux: [], compteurRecu: 100 };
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
