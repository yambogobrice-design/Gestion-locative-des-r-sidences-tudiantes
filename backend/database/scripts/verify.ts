import "dotenv/config";
import { Pool, PoolClient } from "pg";

const connectionString = process.env.DATABASE_URL;
if (!connectionString) {
  throw new Error("DATABASE_URL manquant dans .env");
}

const EXPECTED_TABLES = [
  "campus",
  "batiment",
  "chambre",
  "utilisateur",
  "etudiant",
  "demande_logement",
  "attribution",
  "etat_des_lieux",
  "paiement",
  "quitus",
  "attestation_a_jour",
  "score_risque_retard",
  "journal_audit",
];

let allPassed = true;

function report(ok: boolean, label: string, detail?: string) {
  const icon = ok ? "✅" : "❌";
  console.log(`${icon} ${label}${detail ? ` (${detail})` : ""}`);
  if (!ok) allPassed = false;
}

async function expectError(
  client: PoolClient,
  savepoint: string,
  fn: () => Promise<unknown>
): Promise<boolean> {
  await client.query(`SAVEPOINT ${savepoint}`);
  try {
    await fn();
    await client.query(`ROLLBACK TO SAVEPOINT ${savepoint}`);
    return false;
  } catch {
    await client.query(`ROLLBACK TO SAVEPOINT ${savepoint}`);
    return true;
  }
}

async function main() {
  const pool = new Pool({ connectionString });
  const client = await pool.connect();

  try {
    // 1. 13 tables présentes (+ _prisma_migrations)
    const tablesRes = await client.query<{ tablename: string }>(
      `SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename`
    );
    const tableNames = tablesRes.rows.map((r) => r.tablename);
    const missing = EXPECTED_TABLES.filter((t) => !tableNames.includes(t));
    const hasMigrations = tableNames.includes("_prisma_migrations");
    report(
      missing.length === 0 && hasMigrations,
      "1. 13 tables métier + _prisma_migrations présentes",
      missing.length > 0 ? `manquantes: ${missing.join(", ")}` : `${tableNames.length} tables`
    );

    // Toutes les vérifications suivantes s'exécutent dans une transaction annulée (ROLLBACK)
    await client.query("BEGIN");

    // Données de base temporaires dans la transaction
    const campusRes = await client.query<{ id: string }>(
      `INSERT INTO campus (id, nom, localisation)
       VALUES (gen_random_uuid(), 'Campus Test Verify', 'Test')
       RETURNING id`
    );
    const campusId = campusRes.rows[0].id;

    const batRes = await client.query<{ id: string }>(
      `INSERT INTO batiment (id, campus_id, code, genre_habituel, mixite_autorisee)
       VALUES (gen_random_uuid(), $1, 'BAT-TEST', 'MASCULIN', false)
       RETURNING id`,
      [campusId]
    );
    const batimentId = batRes.rows[0].id;

    const chRes = await client.query<{ id: string }>(
      `INSERT INTO chambre (id, batiment_id, numero, type_chambre, capacite, places_disponibles, loyer_mensuel, statut)
       VALUES (gen_random_uuid(), $1, '101', 'DOUBLE', 2, 2, 25000.00, 'LIBRE')
       RETURNING id`,
      [batimentId]
    );
    const chambreId = chRes.rows[0].id;

    // 2. Doublon chambre (batiment_id, numero) refusé
    const dupChambre = await expectError(client, "sp_dup_chambre", () =>
      client.query(
        `INSERT INTO chambre (id, batiment_id, numero, type_chambre, capacite, places_disponibles, loyer_mensuel)
         VALUES (gen_random_uuid(), $1, '101', 'SIMPLE', 1, 1, 30000.00)`,
        [batimentId]
      )
    );
    report(dupChambre, "2. Doublon chambre (batiment_id, numero) refusé");

    // 3. places_disponibles > capacite refusé ; capacite = 3 refusé
    const placesGtCap = await expectError(client, "sp_places_gt_cap", () =>
      client.query(
        `INSERT INTO chambre (id, batiment_id, numero, type_chambre, capacite, places_disponibles, loyer_mensuel)
         VALUES (gen_random_uuid(), $1, '102', 'SIMPLE', 1, 2, 30000.00)`,
        [batimentId]
      )
    );
    const cap3 = await expectError(client, "sp_cap_3", () =>
      client.query(
        `INSERT INTO chambre (id, batiment_id, numero, type_chambre, capacite, places_disponibles, loyer_mensuel)
         VALUES (gen_random_uuid(), $1, '103', 'DOUBLE', 3, 3, 30000.00)`,
        [batimentId]
      )
    );
    report(placesGtCap && cap3, "3. places_disponibles > capacite et capacite = 3 refusés");

    // 4. role invalide refusé ; statut de chambre invalide refusé
    const badRole = await expectError(client, "sp_bad_role", () =>
      client.query(
        `INSERT INTO utilisateur (id, identifiant, nom, prenom, email, mot_de_passe_hash, role)
         VALUES (gen_random_uuid(), 'test_bad', 'Nom', 'Prenom', 'bad@example.com', 'hash', 'ADMIN_INVALIDE')`
      )
    );
    const badStatut = await expectError(client, "sp_bad_statut", () =>
      client.query(
        `INSERT INTO chambre (id, batiment_id, numero, type_chambre, capacite, places_disponibles, loyer_mensuel, statut)
         VALUES (gen_random_uuid(), $1, '104', 'SIMPLE', 1, 1, 30000.00, 'INVALIDE')`,
        [batimentId]
      )
    );
    report(badRole && badStatut, "4. role utilisateur invalide et statut chambre invalide refusés");

    // Créer un utilisateur + étudiant valides pour les tests suivants
    const userRes = await client.query<{ id: string }>(
      `INSERT INTO utilisateur (id, identifiant, nom, prenom, email, mot_de_passe_hash, role, campus_id)
       VALUES (gen_random_uuid(), 'etu_test', 'Test', 'Etudiant', 'etu_test@2ie-edu.org', '$2b$10$hashplaceholder', 'ETUDIANT', $1)
       RETURNING id`,
      [campusId]
    );
    const userId = userRes.rows[0].id;

    await client.query(
      `INSERT INTO etudiant (utilisateur_id, matricule, annee_academique)
       VALUES ($1, 'MAT-TEST-001', '2026-2027')`,
      [userId]
    );

    // 5. Deux demandes actives même étudiant & année refusées ; 2e acceptée si 1re REJETEE
    const dem1Res = await client.query<{ id: string }>(
      `INSERT INTO demande_logement (id, reference_suivi, etudiant_id, annee_universitaire, type_chambre_souhaite, avec_caution, statut)
       VALUES (gen_random_uuid(), 'DEM-TEST-001', $1, '2026-2027', 'SIMPLE', true, 'EN_ATTENTE')
       RETURNING id`,
      [userId]
    );
    const dem1Id = dem1Res.rows[0].id;

    const dupActiveDem = await expectError(client, "sp_dup_active_dem", () =>
      client.query(
        `INSERT INTO demande_logement (id, reference_suivi, etudiant_id, annee_universitaire, type_chambre_souhaite, avec_caution, statut)
         VALUES (gen_random_uuid(), 'DEM-TEST-002', $1, '2026-2027', 'DOUBLE', true, 'VALIDEE')`,
        [userId]
      )
    );

    // Rejeter la 1re demande puis insérer une 2e demande active
    await client.query(
      `UPDATE demande_logement SET statut = 'REJETEE' WHERE id = $1`,
      [dem1Id]
    );
    const dem2Res = await client.query<{ id: string }>(
      `INSERT INTO demande_logement (id, reference_suivi, etudiant_id, annee_universitaire, type_chambre_souhaite, avec_caution, statut)
       VALUES (gen_random_uuid(), 'DEM-TEST-003', $1, '2026-2027', 'DOUBLE', true, 'EN_ATTENTE')
       RETURNING id`,
      [userId]
    );
    const dem2Id = dem2Res.rows[0].id;
    report(
      dupActiveDem && Boolean(dem2Id),
      "5. Index partiel demande_logement (2 actives refusées, 2e acceptée après REJETEE)"
    );

    // 6. Deux attributions même demande refusées ; deux quitus même attribution refusés ; deux états des lieux même type refusés
    const attrRes = await client.query<{ id: string }>(
      `INSERT INTO attribution (id, demande_id, chambre_id)
       VALUES (gen_random_uuid(), $1, $2)
       RETURNING id`,
      [dem2Id, chambreId]
    );
    const attrId = attrRes.rows[0].id;

    const dupAttr = await expectError(client, "sp_dup_attr", () =>
      client.query(
        `INSERT INTO attribution (id, demande_id, chambre_id)
         VALUES (gen_random_uuid(), $1, $2)`,
        [dem2Id, chambreId]
      )
    );

    await client.query(
      `INSERT INTO quitus (id, attribution_id, numero_quitus, date_emission, solde_apure, etat_sortie_valide)
       VALUES (gen_random_uuid(), $1, 'QUIT-TEST-001', now(), true, true)`,
      [attrId]
    );
    const dupQuitus = await expectError(client, "sp_dup_quitus", () =>
      client.query(
        `INSERT INTO quitus (id, attribution_id, numero_quitus, date_emission, solde_apure, etat_sortie_valide)
         VALUES (gen_random_uuid(), $1, 'QUIT-TEST-002', now(), true, true)`,
        [attrId]
      )
    );

    await client.query(
      `INSERT INTO etat_des_lieux (id, attribution_id, type, date_constat)
       VALUES (gen_random_uuid(), $1, 'ENTREE', now())`,
      [attrId]
    );
    const dupEdl = await expectError(client, "sp_dup_edl", () =>
      client.query(
        `INSERT INTO etat_des_lieux (id, attribution_id, type, date_constat)
         VALUES (gen_random_uuid(), $1, 'ENTREE', now())`,
        [attrId]
      )
    );
    report(
      dupAttr && dupQuitus && dupEdl,
      "6. Unicité attribution/demande, quitus/attribution et etat_des_lieux(attribution, type)"
    );

    // 7. montant <= 0 dans paiement refusé ; reference_paiement en double refusée
    const badMontant = await expectError(client, "sp_bad_montant", () =>
      client.query(
        `INSERT INTO paiement (id, reference_paiement, numero_recu, etudiant_id, attribution_id, type, montant, periode_concernee, date_versement)
         VALUES (gen_random_uuid(), 'PAY-BAD-001', 'REC-BAD-001', $1, $2, 'LOYER', 0, '2026-10', CURRENT_DATE)`,
        [userId, attrId]
      )
    );
    await client.query(
      `INSERT INTO paiement (id, reference_paiement, numero_recu, etudiant_id, attribution_id, type, montant, periode_concernee, date_versement)
       VALUES (gen_random_uuid(), 'PAY-OK-001', 'REC-OK-001', $1, $2, 'LOYER', 25000.00, '2026-10', CURRENT_DATE)`,
      [userId, attrId]
    );
    const dupRefPaiement = await expectError(client, "sp_dup_pay", () =>
      client.query(
        `INSERT INTO paiement (id, reference_paiement, numero_recu, etudiant_id, attribution_id, type, montant, periode_concernee, date_versement)
         VALUES (gen_random_uuid(), 'PAY-OK-001', 'REC-OK-002', $1, $2, 'LOYER', 25000.00, '2026-10', CURRENT_DATE)`,
        [userId, attrId]
      )
    );
    report(
      badMontant && dupRefPaiement,
      "7. paiement montant <= 0 et reference_paiement en double refusés"
    );

    // 8. UPDATE/DELETE sur journal_audit refusés par le trigger
    const auditRes = await client.query<{ id: string }>(
      `INSERT INTO journal_audit (id, entite, entite_id, action, auteur_id, details)
       VALUES (gen_random_uuid(), 'campus', $1, 'CREATION', $2, '{"test":true}')
       RETURNING id`,
      [campusId, userId]
    );
    const auditId = auditRes.rows[0].id;

    const noUpdateAudit = await expectError(client, "sp_upd_audit", () =>
      client.query(`UPDATE journal_audit SET details = '{"tampered":true}' WHERE id = $1`, [
        auditId,
      ])
    );
    const noDeleteAudit = await expectError(client, "sp_del_audit", () =>
      client.query(`DELETE FROM journal_audit WHERE id = $1`, [auditId])
    );
    report(
      noUpdateAudit && noDeleteAudit,
      "8. Trigger journal_audit immuable (UPDATE et DELETE refusés)"
    );

    await client.query("ROLLBACK");
  } finally {
    client.release();
    await pool.end();
  }

  if (!allPassed) {
    process.exitCode = 1;
  }
}

main().catch((err) => {
  console.error("Erreur lors de la vérification :", err);
  process.exitCode = 1;
});
