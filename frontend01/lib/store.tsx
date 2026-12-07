"use client";

import React, { createContext, useCallback, useContext, useEffect, useReducer, useState } from "react";
import {
  aujourdhui,
  AttributionExceptionnelle,
  Demande,
  EtatApplication,
  EtatDesLieux,
  etatInitial,
  Role,
  SEMESTRE_COURANT,
  StatutDemande,
  TARIFS,
  TypeChambre,
} from "./data";

const CLE_ETAT = "resigest-etat-v1";
const CLE_SESSION = "resigest-session-v1";

export interface Session {
  role: Role;
  nom: string;
  email: string;
  etudiantId?: string;
}

type Action =
  | { type: "charger"; etat: EtatApplication }
  | { type: "reinitialiser" }
  | { type: "decider"; demandeId: string; statut: StatutDemande; motif?: string; auteur: string }
  | { type: "attribuer"; demandeId: string; chambreId: string; exceptionnelle?: AttributionExceptionnelle; auteur: string }
  | { type: "deposer"; etudiantId: string; typeSouhaite: TypeChambre; reprise: boolean; chambreReprise?: string; commentaire?: string; auteur: string }
  | { type: "soumettreQuitus"; etudiantId: string; reference: string }
  | { type: "deciderQuitus"; etudiantId: string; valide: boolean }
  | { type: "validerPaiement"; paiementId: string }
  | { type: "remettreCles"; demandeId: string; edl: Omit<EtatDesLieux, "id" | "type" | "date">; auteur: string }
  | { type: "sortie"; chambreId: string; etudiantId: string; edl: Omit<EtatDesLieux, "id" | "type" | "date" | "chambreId" | "etudiantId"> }
  | { type: "basculerMaintenance"; chambreId: string };

function ajouterHistorique(d: Demande, action: string, auteur: string): Demande {
  return { ...d, historique: [...d.historique, { date: aujourdhui(), action, auteur }] };
}

const ACTION_STATUT: Record<StatutDemande, string> = {
  soumise: "Demande remise à l'état soumise",
  en_instruction: "Instruction ouverte",
  validee: "Demande validée",
  liste_attente: "Mise en liste d'attente",
  attribuee: "Chambre attribuée",
  rejetee: "Demande rejetée",
};

function reducer(etat: EtatApplication, action: Action): EtatApplication {
  switch (action.type) {
    case "charger":
      return action.etat;
    case "reinitialiser":
      return etatInitial();
    case "decider":
      return {
        ...etat,
        demandes: etat.demandes.map((d) =>
          d.id === action.demandeId
            ? ajouterHistorique(
                { ...d, statut: action.statut, motif: action.motif ?? d.motif },
                ACTION_STATUT[action.statut] + (action.motif ? ` : ${action.motif}` : ""),
                action.auteur,
              )
            : d,
        ),
      };
    case "attribuer": {
      const demande = etat.demandes.find((d) => d.id === action.demandeId);
      const chambre = etat.chambres.find((c) => c.id === action.chambreId);
      if (!demande || !chambre || chambre.occupants.length >= chambre.capacite) return etat;
      const nouveauxPaiements = [
        {
          id: `PAY-${Date.now()}-L`,
          etudiantId: demande.etudiantId,
          nature: "loyer" as const,
          semestre: SEMESTRE_COURANT,
          montant: TARIFS.loyer[chambre.type],
          statut: "en_attente" as const,
        },
        ...(demande.reprise
          ? []
          : [
              {
                id: `PAY-${Date.now()}-C`,
                etudiantId: demande.etudiantId,
                nature: "caution" as const,
                semestre: SEMESTRE_COURANT,
                montant: TARIFS.caution,
                statut: "en_attente" as const,
              },
            ]),
      ];
      const libelle = action.exceptionnelle
        ? `Attribution exceptionnelle de ${chambre.id} du ${action.exceptionnelle.debut} au ${action.exceptionnelle.fin} (autorisée par ${action.exceptionnelle.autorisePar})`
        : `Chambre ${chambre.id} attribuée`;
      return {
        ...etat,
        chambres: etat.chambres.map((c) => (c.id === chambre.id ? { ...c, occupants: [...c.occupants, demande.etudiantId] } : c)),
        demandes: etat.demandes.map((d) =>
          d.id === demande.id
            ? ajouterHistorique(
                { ...d, statut: "attribuee", chambreId: chambre.id, exceptionnelle: action.exceptionnelle, clesRemises: false },
                libelle,
                action.auteur,
              )
            : d,
        ),
        paiements: [...etat.paiements, ...nouveauxPaiements],
      };
    }
    case "deposer": {
      const numero = etat.demandes.length + 1;
      const id = `DEM-2026-${String(numero).padStart(3, "0")}`;
      const etu = etat.etudiants.find((e) => e.id === action.etudiantId);
      return {
        ...etat,
        demandes: [
          ...etat.demandes,
          {
            id,
            etudiantId: action.etudiantId,
            typeSouhaite: action.typeSouhaite,
            dateDepot: aujourdhui(),
            reprise: action.reprise,
            chambreReprise: action.chambreReprise,
            commentaire: action.commentaire,
            pieces: { autorisationAcces: !!etu?.autorisationAcces, copiePaiement: etu?.quitus === "valide" },
            statut: "soumise",
            historique: [{ date: aujourdhui(), action: action.reprise ? "Demande déposée (reprise)" : "Demande déposée", auteur: action.auteur }],
          },
        ],
      };
    }
    case "soumettreQuitus":
      return {
        ...etat,
        etudiants: etat.etudiants.map((e) => (e.id === action.etudiantId ? { ...e, quitus: "soumis", quitusReference: action.reference } : e)),
      };
    case "deciderQuitus":
      return {
        ...etat,
        etudiants: etat.etudiants.map((e) => (e.id === action.etudiantId ? { ...e, quitus: action.valide ? "valide" : "rejete" } : e)),
        demandes: etat.demandes.map((d) =>
          d.etudiantId === action.etudiantId && action.valide ? { ...d, pieces: { ...d.pieces, copiePaiement: true } } : d,
        ),
      };
    case "validerPaiement": {
      const compteur = etat.compteurRecu + 1;
      return {
        ...etat,
        compteurRecu: compteur,
        paiements: etat.paiements.map((p) =>
          p.id === action.paiementId
            ? { ...p, statut: "valide", recu: `REC-2026-${String(compteur).padStart(4, "0")}`, datePaiement: aujourdhui() }
            : p,
        ),
      };
    }
    case "remettreCles": {
      return {
        ...etat,
        demandes: etat.demandes.map((d) =>
          d.id === action.demandeId ? ajouterHistorique({ ...d, clesRemises: true }, "Clés remises, état des lieux d'entrée réalisé", action.auteur) : d,
        ),
        etatsDesLieux: [...etat.etatsDesLieux, { ...action.edl, id: `EDL-${Date.now()}`, type: "entree", date: aujourdhui() }],
      };
    }
    case "sortie":
      return {
        ...etat,
        chambres: etat.chambres.map((c) =>
          c.id === action.chambreId ? { ...c, occupants: c.occupants.filter((o) => o !== action.etudiantId) } : c,
        ),
        etatsDesLieux: [
          ...etat.etatsDesLieux,
          { ...action.edl, chambreId: action.chambreId, etudiantId: action.etudiantId, id: `EDL-${Date.now()}`, type: "sortie", date: aujourdhui() },
        ],
      };
    case "basculerMaintenance":
      return {
        ...etat,
        chambres: etat.chambres.map((c) =>
          c.id === action.chambreId ? { ...c, etat: c.etat === "maintenance" ? "disponible" : "maintenance" } : c,
        ),
      };
  }
}

interface ContexteValeur {
  etat: EtatApplication;
  dispatch: (action: Action) => void;
  session: Session | null;
  pret: boolean;
  connecter: (s: Session) => void;
  deconnecter: () => void;
  /** Demande à pré-sélectionner sur l'écran d'attribution (non persistée). */
  demandeCiblee: string | null;
  ciblerDemande: (id: string | null) => void;
}

const Contexte = createContext<ContexteValeur | null>(null);

interface EtatRacine {
  etat: EtatApplication;
  session: Session | null;
  pret: boolean;
}

type ActionRacine =
  | { type: "hydrater"; etat: EtatApplication | null; session: Session | null }
  | { type: "session"; session: Session | null }
  | { type: "metier"; action: Action };

function reducerRacine(r: EtatRacine, a: ActionRacine): EtatRacine {
  switch (a.type) {
    case "hydrater":
      return { etat: a.etat ?? r.etat, session: a.session, pret: true };
    case "session":
      return { ...r, session: a.session };
    case "metier":
      return { ...r, etat: reducer(r.etat, a.action) };
  }
}

function lire<T>(cle: string): T | null {
  try {
    const brut = localStorage.getItem(cle);
    return brut ? (JSON.parse(brut) as T) : null;
  } catch {
    return null; // stockage indisponible : on garde l'état initial
  }
}

export function ResiGestProvider({ children }: { children: React.ReactNode }) {
  const [racine, envoyer] = useReducer(reducerRacine, undefined, () => ({ etat: etatInitial(), session: null, pret: false }));
  const { etat, session, pret } = racine;

  // Chargement depuis le navigateur après le premier rendu (évite les écarts d'hydratation)
  useEffect(() => {
    envoyer({ type: "hydrater", etat: lire<EtatApplication>(CLE_ETAT), session: lire<Session>(CLE_SESSION) });
  }, []);

  useEffect(() => {
    if (!pret) return;
    try {
      localStorage.setItem(CLE_ETAT, JSON.stringify(etat));
      if (session) localStorage.setItem(CLE_SESSION, JSON.stringify(session));
      else localStorage.removeItem(CLE_SESSION);
    } catch {
      /* ignoré */
    }
  }, [etat, session, pret]);

  const dispatch = useCallback((action: Action) => envoyer({ type: "metier", action }), []);
  const connecter = useCallback((s: Session) => envoyer({ type: "session", session: s }), []);
  const deconnecter = useCallback(() => envoyer({ type: "session", session: null }), []);
  const [demandeCiblee, ciblerDemande] = useState<string | null>(null);

  return (
    <Contexte.Provider value={{ etat, dispatch, session, pret, connecter, deconnecter, demandeCiblee, ciblerDemande }}>{children}</Contexte.Provider>
  );
}

export function useResiGest() {
  const ctx = useContext(Contexte);
  if (!ctx) throw new Error("useResiGest doit être utilisé dans <ResiGestProvider>");
  return ctx;
}

export function useEtudiant(id?: string) {
  const { etat } = useResiGest();
  return etat.etudiants.find((e) => e.id === id);
}
