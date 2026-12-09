import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import TitreEcran from "../TitreEcran";

afterEach(cleanup);

describe("TitreEcran", () => {
  it("affiche le titre de l'écran", () => {
    render(<TitreEcran titre="Ma demande de logement" />);
    expect(screen.getByRole("heading", { level: 1, name: "Ma demande de logement" })).toBeDefined();
  });

  it("affiche le sous-titre et le bloc de droite quand ils sont fournis", () => {
    render(<TitreEcran titre="Mon solde" sousTitre="Semestre S1 2026-2027" droite={<span>B2-104</span>} />);
    expect(screen.getByText("Semestre S1 2026-2027")).toBeDefined();
    expect(screen.getByText("B2-104")).toBeDefined();
  });

  it("affiche le lien de retour quand une destination est fournie", () => {
    render(<TitreEcran titre="Paiements" retour="/Etudiants" />);
    const lien = screen.getByRole("link", { name: "Retour" });
    expect(lien).toBeDefined();
    expect(lien.getAttribute("href")).toBe("/Etudiants");
  });

  it("n'affiche ni sous-titre ni retour par défaut", () => {
    render(<TitreEcran titre="Profil" />);
    expect(screen.queryByRole("link", { name: "Retour" })).toBeNull();
  });
});
