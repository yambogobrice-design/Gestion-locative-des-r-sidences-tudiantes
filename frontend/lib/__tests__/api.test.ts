import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ErreurApi, appelApi, enregistrerJeton, lireJeton, lister, montant, versMontant } from "../api";

function jsonReponse(status: number, corps: unknown): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => (corps === null ? "" : JSON.stringify(corps)),
  } as unknown as Response;
}

const mockFetch = (...reponses: Response[]) => {
  const f = vi.mocked(fetch);
  for (const r of reponses) f.mockResolvedValueOnce(r);
  return f;
};

const stockage = new Map<string, string>();

beforeEach(() => {
  stockage.clear();
  vi.stubGlobal("localStorage", {
    getItem: (cle: string) => stockage.get(cle) ?? null,
    setItem: (cle: string, valeur: string) => void stockage.set(cle, valeur),
    removeItem: (cle: string) => void stockage.delete(cle),
    clear: () => stockage.clear(),
  });
  vi.stubGlobal("fetch", vi.fn());
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("jeton de session", () => {
  it("s'enregistre et se relit", () => {
    expect(lireJeton()).toBeNull();
    enregistrerJeton("abc");
    expect(lireJeton()).toBe("abc");
    enregistrerJeton(null);
    expect(lireJeton()).toBeNull();
  });
});

describe("appelApi", () => {
  it("relit l'API via /api/v1 et porte le jeton d'autorisation", async () => {
    enregistrerJeton("jeton-1");
    const f = mockFetch(jsonReponse(200, { items: [1, 2] }));
    const r = await appelApi<{ items: number[] }>("/chambres");
    expect(r.items).toEqual([1, 2]);
    const [url, init] = f.mock.calls[0];
    expect(url).toBe("/api/v1/chambres");
    expect((init!.headers as Record<string, string>).Authorization).toBe("Bearer jeton-1");
  });

  it("sérialise un corps JSON et pose le Content-Type", async () => {
    const f = mockFetch(jsonReponse(201, { id: "x" }));
    await appelApi("/demandes", { methode: "POST", corps: { statut: "VALIDEE" } });
    const [, init] = f.mock.calls[0];
    expect(init!.method).toBe("POST");
    expect(JSON.parse(String(init!.body))).toEqual({ statut: "VALIDEE" });
    expect((init!.headers as Record<string, string>)["Content-Type"]).toBe("application/json");
  });

  it("efface le jeton et lève ErreurApi sur un 401", async () => {
    enregistrerJeton("perime");
    mockFetch(jsonReponse(401, { code: "JETON_INVALIDE", message: "Session expirée." }));
    await expect(appelApi("/auth/moi")).rejects.toMatchObject({
      statut: 401,
      code: "JETON_INVALIDE",
    });
    expect(lireJeton()).toBeNull();
  });

  it("rejoue une lecture quand le relais renvoie un HTTP_500", async () => {
    const f = mockFetch(
      jsonReponse(500, { message: "Erreur du serveur ResiGest." }),
      jsonReponse(200, { ok: true }),
    );
    const r = await appelApi<{ ok: boolean }>("/chambres");
    expect(r.ok).toBe(true);
    expect(f).toHaveBeenCalledTimes(2);
  });

  it("ne rejoue jamais une écriture sur une erreur serveur", async () => {
    const f = mockFetch(jsonReponse(500, { message: "Erreur du serveur ResiGest." }));
    await expect(appelApi("/demandes", { methode: "POST", corps: {} })).rejects.toMatchObject({
      statut: 500,
    });
    expect(f).toHaveBeenCalledTimes(1);
  });

  it("lève API_INJOIGNABLE quand fetch échoue", async () => {
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError("network down"));
    await expect(appelApi("/chambres")).rejects.toMatchObject({ statut: 0, code: "API_INJOIGNABLE" });
  });
});

describe("lister", () => {
  it("renvoie les items d'une réponse paginée", async () => {
    mockFetch(jsonReponse(200, { items: ["a", "b"] }));
    await expect(lister("/etudiants")).resolves.toEqual(["a", "b"]);
  });

  it("renvoie une liste vide pour un profil non autorisé (403)", async () => {
    mockFetch(jsonReponse(403, { code: "ACCES_REFUSE", message: "Profil non autorisé." }));
    await expect(lister("/etudiants")).resolves.toEqual([]);
  });
});

describe("montants", () => {
  it("montant et versMontant se répondent", () => {
    expect(montant("12500.50")).toBe(12500.5);
    expect(montant(null)).toBe(0);
    expect(montant(undefined)).toBe(0);
    expect(versMontant(12500.5)).toBe("12500.50");
  });

  it("ErreurApi expose son code et ses champs", () => {
    const e = new ErreurApi(422, "CHAMBRE_PLEINE", "Plus de place.", { chambre_id: "occupée" });
    expect(e.message).toBe("Plus de place.");
    expect(e.champs).toEqual({ chambre_id: "occupée" });
  });
});
