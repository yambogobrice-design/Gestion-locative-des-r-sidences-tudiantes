// Client de l'API ResiGest (FastAPI, contrat OpenAPI V5).
// Les appels passent par /api/v1 : Next.js les relaie vers le backend (voir next.config.ts),
// ce qui évite toute configuration CORS côté navigateur.

const BASE = "/api/v1";
const CLE_JETON = "resigest-jeton";

/** Erreur métier renvoyée par l'API au format unique { code, message, champs }. */
export class ErreurApi extends Error {
  constructor(
    public statut: number,
    public code: string,
    message: string,
    public champs?: Record<string, string> | null,
  ) {
    super(message);
  }
}

export function lireJeton(): string | null {
  try {
    return localStorage.getItem(CLE_JETON);
  } catch {
    return null;
  }
}

export function enregistrerJeton(jeton: string | null) {
  try {
    if (jeton) localStorage.setItem(CLE_JETON, jeton);
    else localStorage.removeItem(CLE_JETON);
  } catch {
    /* stockage indisponible : la session ne survivra pas au rechargement */
  }
}

type Options = { methode?: string; corps?: unknown; formulaire?: FormData };

export async function appelApi<T>(chemin: string, options: Options = {}): Promise<T> {
  try {
    return await appel<T>(chemin, options);
  } catch (e) {
    // Le relais de Next.js peut tomber sur une connexion que l'API vient de fermer
    // (ECONNRESET) : il répond alors 500 sans le format d'erreur de l'API. Une lecture
    // peut être rejouée sans risque ; les écritures ne le sont jamais.
    const lecture = (options.methode ?? "GET") === "GET";
    if (lecture && e instanceof ErreurApi && e.statut >= 500 && e.code === `HTTP_${e.statut}`) return appel<T>(chemin, options);
    throw e;
  }
}

async function appel<T>(chemin: string, { methode = "GET", corps, formulaire }: Options = {}): Promise<T> {
  const entetes: Record<string, string> = { Accept: "application/json" };
  const jeton = lireJeton();
  if (jeton) entetes.Authorization = `Bearer ${jeton}`;
  let body: BodyInit | undefined;
  if (formulaire) body = formulaire;
  else if (corps !== undefined) {
    entetes["Content-Type"] = "application/json";
    body = JSON.stringify(corps);
  }

  let reponse: Response;
  try {
    reponse = await fetch(`${BASE}${chemin}`, { method: methode, headers: entetes, body });
  } catch {
    throw new ErreurApi(0, "API_INJOIGNABLE", "Le serveur ResiGest ne répond pas. Vérifiez que l'API est démarrée.");
  }
  if (reponse.status === 204) return undefined as T;
  const texte = await reponse.text();
  let donnees: unknown = null;
  try {
    donnees = texte ? JSON.parse(texte) : null;
  } catch {
    donnees = null;
  }
  if (!reponse.ok) {
    const e = (donnees ?? {}) as { code?: string; message?: string; champs?: Record<string, string> };
    if (reponse.status === 401) enregistrerJeton(null);
    throw new ErreurApi(
      reponse.status,
      e.code ?? `HTTP_${reponse.status}`,
      e.message ?? (reponse.status >= 500 ? "Erreur du serveur ResiGest." : "Requête refusée par le serveur."),
      e.champs,
    );
  }
  return donnees as T;
}

/** Charge une liste paginée ; un profil non autorisé (403) obtient une liste vide. */
export async function lister<T>(chemin: string): Promise<T[]> {
  try {
    const page = await appelApi<{ items: T[] }>(chemin);
    return page.items;
  } catch (e) {
    if (e instanceof ErreurApi && e.statut === 403) return [];
    throw e;
  }
}

/** Charge une image protégée (jeton requis) et renvoie une URL d'objet pour <img>. */
export async function imageAutorisee(url: string): Promise<string> {
  const entetes: Record<string, string> = { Accept: "image/*" };
  const jeton = lireJeton();
  if (jeton) entetes.Authorization = `Bearer ${jeton}`;
  const reponse = await fetch(url, { headers: entetes });
  if (!reponse.ok) throw new ErreurApi(reponse.status, `HTTP_${reponse.status}`, "Image indisponible.");
  return URL.createObjectURL(await reponse.blob());
}

// --- Formes renvoyées par l'API -------------------------------------------------------

export type RoleApi = "ETUDIANT" | "GESTIONNAIRE_DSG" | "RESPONSABLE_DSG" | "CONCIERGE" | "COMPTABLE";

export interface MoiApi {
  id: string;
  nom: string;
  prenom: string;
  role: RoleApi;
  campus_id: string | null;
  matricule: string | null;
  identifiant: string | null;
  email: string | null;
  sexe: "M" | "F" | null;
  autorisation_acces_valide: boolean | null;
}

export interface ChambreApi {
  id: string;
  batiment_id: string;
  batiment_code: string;
  numero: string;
  type_chambre: "SIMPLE" | "DOUBLE";
  capacite: number;
  places_disponibles: number;
  loyer_mensuel: string;
  en_maintenance: boolean;
  occupants: string[];
}

export type StatutDemandeApi = "EN_ATTENTE" | "EN_INSTRUCTION" | "LISTE_ATTENTE" | "VALIDEE" | "ATTRIBUEE" | "REJETEE" | "CLOTUREE" | "ANNULEE";

export interface DemandeApi {
  id: string;
  reference_suivi: string;
  etudiant_id: string;
  campus_id: string;
  annee_universitaire: string;
  type_chambre_souhaite: "SIMPLE" | "DOUBLE";
  renouvellement: boolean;
  avec_caution: boolean;
  statut: StatutDemandeApi;
  date_depot: string;
  motif: string | null;
  date_decision: string | null;
  attribution_id: string | null;
  chambre_id: string | null;
  chambre_libelle: string | null;
  cles_remises: boolean;
}

export type StatutQuitusApi = "EN_ATTENTE" | "VALIDE" | "REFUSE";

export interface EtudiantApi {
  id: string;
  matricule: string;
  nom: string;
  prenom: string;
  email: string;
  sexe: "M" | "F" | null;
  annee_academique: string;
  autorisation_acces_valide: boolean;
  quitus_statut: StatutQuitusApi | null;
  quitus_reference: string | null;
  quitus_semestre: string | null;
}

export interface QuitusApi {
  id: string;
  etudiant_id: string;
  semestre: string;
  montant_declare: string;
  reference_versement: string;
  statut: StatutQuitusApi;
  date_soumission: string;
  date_decision: string | null;
  motif: string | null;
  etudiant_nom: string | null;
  etudiant_prenom: string | null;
  matricule: string | null;
  preuve_disponible: boolean;
}

export interface SuiviApi {
  id: string;
  etudiant_id: string;
  attribution_id: string;
  chambre: string;
  nature: "LOYER" | "CAUTION";
  periode_concernee: string | null;
  date_echeance: string | null;
  montant_du: string;
  montant_verse: string;
  solde: string;
  statut: "EN_ATTENTE" | "PARTIEL" | "REGLE";
  numero_recu: string | null;
  paiement_id: string | null;
  date_versement: string | null;
}

export interface AttributionApi {
  id: string;
  demande_id: string;
  chambre_id: string;
  date_attribution: string;
  active: boolean;
  cles_remises: boolean;
  campus_id: string;
  batiment_code: string;
  chambre_numero: string;
  etudiant_id: string;
  etudiant_nom: string;
  etudiant_prenom: string;
  matricule: string;
  reference_suivi: string | null;
  date_sortie_prevue: string | null;
  sortie_constatee: boolean;
  dossier_valide: boolean;
  date_entree_effective: string | null;
}

export interface EtatDesLieuxApi {
  id: string;
  attribution_id: string;
  type: "ENTREE" | "SORTIE";
  date_constat: string;
  observations: string | null;
  retenue_caution: string;
}

export interface ConstatApi {
  id: string;
  zone: string;
  paire: number | null;
  source: "VISION" | "CONCIERGE";
  statut: "NOUVELLE" | "A_VERIFIER" | "PREEXISTANT" | "DOUBLON" | "REJETE";
  type: string;
  gravite: "LEGERE" | "MOYENNE" | "IMPORTANTE";
  confiance: number | null;
  motif: string | null;
  doublon_de: string | null;
  montant_fcfa: string;
  pris_en_compte: boolean;
  corrige_par_concierge: boolean;
  commentaire_concierge?: string;
  /** Position relative (0 à 1) du constat sur la photo de sortie. */
  bbox_sortie?: { x: number; y: number; largeur: number; hauteur: number } | null;
}

export interface ZoneApi {
  zone: string;
  paire: number;
  statut: string;
  raisons: string[];
  details: string[];
  verifiee_par_concierge: boolean;
}

export interface ZoneAVerifierApi {
  niveau: "ZONE" | "CONSTAT";
  zone: string;
  paire: number | null;
  constat_id: string | null;
  raisons: string[];
  detail: string;
}

export interface AnalyseApi {
  id: string;
  attribution_id: string;
  statut: "A_VERIFIER" | "PROPOSEE" | "VALIDEE" | "REJETEE";
  constats: ConstatApi[];
  zones: ZoneApi[];
  zones_a_verifier: ZoneAVerifierApi[];
  caution_fcfa: string;
  retenue_proposee_fcfa: string;
  restitution_proposee_fcfa: string;
  retenue_validee_fcfa: string | null;
  version_methode: string;
  version_bareme: string;
  bareme_fictif: boolean;
  avertissements: string[];
  historique_corrections: Record<string, unknown>[];
  motif_decision: string | null;
  date_creation: string;
  date_maj: string;
}

export interface AttestationApi {
  id: string;
  etudiant_id: string;
  numero_attestation: string;
  annee_concernee: string;
  date_delivrance: string;
  est_valide: boolean;
}

export interface NotificationApi {
  id: string;
  type: string;
  message: string;
  entite_id: string | null;
  lu: boolean;
  cree_le: string;
}

/** Montant JSON (chaîne à deux décimales) vers nombre de FCFA. */
export const montant = (v: string | null | undefined): number => (v ? Number(v) : 0);

/** Nombre de FCFA vers le format JSON du contrat (chaîne à deux décimales). */
export const versMontant = (n: number): string => n.toFixed(2);
