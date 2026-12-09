import { describe, expect, it } from "vitest";
import {
  Constat,
  Paiement,
  Passeport,
  etatVide,
  formatDate,
  formatFCFA,
  genreBatiment,
  montantConstat,
  montantVerse,
  nomComplet,
  placesLibres,
  resteAPayer,
  retenueProposee,
  semestreDepuisApi,
  semestreVersApi,
} from "../data";

describe("semestres", () => {
  it("convertit « S1 2026-2027 » vers « 2026-2027-S1 » et inversement", () => {
    expect(semestreVersApi("S1 2026-2027")).toBe("2026-2027-S1");
    expect(semestreDepuisApi("2026-2027-S2")).toBe("S2 2026-2027");
    expect(semestreDepuisApi("inconnu")).toBe("inconnu");
  });
});

describe("formats", () => {
  it("formate une date ISO en jj/mm/aaaa", () => {
    expect(formatDate("2026-12-09T10:00:00")).toBe("09/12/2026");
  });

  it("formate un montant en FCFA", () => {
    expect(formatFCFA(12500).replace(/\s/g, " ")).toBe("12 500 FCFA");
  });

  it("compose un nom complet", () => {
    expect(nomComplet({ prenom: "Awa", nom: "KABORE" })).toBe("Awa KABORE");
    expect(nomComplet()).toBe("—");
  });
});

describe("chambres et bâtiments", () => {
  const chambre = (etat: "disponible" | "maintenance", capacite: number, occupants: string[]) =>
    ({ id: "B2-104", batiment: "B2", numero: "104", type: "double", capacite, occupants, etat }) as const;

  it("compte les places libres", () => {
    expect(placesLibres({ ...chambre("disponible", 2, ["e1"]), type: "double" })).toBe(1);
    expect(placesLibres({ ...chambre("maintenance", 2, []), type: "double" })).toBe(0);
  });

  it("retrouve le genre d'un bâtiment", () => {
    expect(genreBatiment("B2")).toBe("M");
    expect(genreBatiment("B10")).toBe("F");
    expect(genreBatiment("ZZ")).toBe("M");
  });
});

describe("paiements", () => {
  const paiement: Paiement = {
    id: "p1",
    etudiantId: "e1",
    nature: "loyer",
    semestre: "S1 2026-2027",
    montant: 150000,
    reste: 50000,
    statut: "en_attente",
  };

  it("calcule le reste à payer et le montant déjà versé", () => {
    expect(resteAPayer(paiement)).toBe(50000);
    expect(montantVerse(paiement)).toBe(100000);
    expect(resteAPayer({ ...paiement, statut: "valide" })).toBe(0);
    expect(resteAPayer({ ...paiement, reste: undefined })).toBe(150000);
  });
});

describe("constats et retenue (module vision)", () => {
  const constat = (statut: Constat["statut"], type: Constat["type"], gravite: Constat["gravite"]): Constat => ({
    id: "c1",
    zone: "mur_lit",
    type,
    gravite,
    statut,
    confiance: 1,
    corrigeParConcierge: false,
  });

  it("ne facture qu'un constat NOUVELLE, selon le barème", () => {
    expect(montantConstat(constat("NOUVELLE", "tache", "MOYENNE"))).toBe(5000);
    expect(montantConstat(constat("NOUVELLE", "trou_casse", "IMPORTANTE"))).toBe(25000);
    expect(montantConstat(constat("PREEXISTANT", "trou_casse", "IMPORTANTE"))).toBe(0);
    expect(montantConstat(constat("REJETE", "tache", "LEGERE"))).toBe(0);
  });

  it("plafonne la retenue proposée à la caution", () => {
    const passeport: Passeport = {
      id: "PAS-1",
      chambreId: "B2-104",
      etudiantId: "e1",
      dateAnalyse: "2026-12-09T10:00:00",
      caution: 50000,
      statut: "ANALYSE",
      trace: [],
      constats: [
        constat("NOUVELLE", "trou_casse", "IMPORTANTE"),
        constat("NOUVELLE", "trou_casse", "IMPORTANTE"),
        constat("NOUVELLE", "trou_casse", "IMPORTANTE"),
      ],
    };
    expect(retenueProposee(passeport)).toBe(50000);
  });
});

describe("état initial", () => {
  it("un état vide contient les listes attendues", () => {
    const etat = etatVide();
    expect(etat.demandes).toEqual([]);
    expect(etat.chambres).toEqual([]);
    expect(etat.passeports).toEqual([]);
    expect(etat.notifications).toEqual([]);
  });
});
