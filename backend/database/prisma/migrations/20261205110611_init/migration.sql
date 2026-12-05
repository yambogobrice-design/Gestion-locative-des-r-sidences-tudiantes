-- CreateTable
CREATE TABLE "campus" (
    "id" UUID NOT NULL,
    "nom" VARCHAR(100) NOT NULL,
    "localisation" VARCHAR(255) NOT NULL,

    CONSTRAINT "campus_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "batiment" (
    "id" UUID NOT NULL,
    "campus_id" UUID NOT NULL,
    "code" VARCHAR(20) NOT NULL,
    "genre_habituel" VARCHAR(10) NOT NULL,
    "mixite_autorisee" BOOLEAN NOT NULL DEFAULT false,

    CONSTRAINT "batiment_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "chambre" (
    "id" UUID NOT NULL,
    "batiment_id" UUID NOT NULL,
    "numero" VARCHAR(10) NOT NULL,
    "type_chambre" VARCHAR(10) NOT NULL,
    "capacite" INTEGER NOT NULL,
    "places_disponibles" INTEGER NOT NULL,
    "loyer_mensuel" DECIMAL(10,2) NOT NULL,
    "statut" VARCHAR(10) NOT NULL DEFAULT 'LIBRE',

    CONSTRAINT "chambre_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "utilisateur" (
    "id" UUID NOT NULL,
    "identifiant" VARCHAR(50) NOT NULL,
    "nom" VARCHAR(100) NOT NULL,
    "prenom" VARCHAR(100) NOT NULL,
    "email" VARCHAR(255) NOT NULL,
    "mot_de_passe_hash" VARCHAR(255) NOT NULL,
    "role" VARCHAR(20) NOT NULL,
    "campus_id" UUID,
    "actif" BOOLEAN NOT NULL DEFAULT true,

    CONSTRAINT "utilisateur_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "etudiant" (
    "utilisateur_id" UUID NOT NULL,
    "matricule" VARCHAR(20) NOT NULL,
    "annee_academique" VARCHAR(9) NOT NULL,
    "autorisation_acces_valide" BOOLEAN NOT NULL DEFAULT false,

    CONSTRAINT "etudiant_pkey" PRIMARY KEY ("utilisateur_id")
);

-- CreateTable
CREATE TABLE "demande_logement" (
    "id" UUID NOT NULL,
    "reference_suivi" VARCHAR(20) NOT NULL,
    "etudiant_id" UUID NOT NULL,
    "annee_universitaire" VARCHAR(9) NOT NULL,
    "type_chambre_souhaite" VARCHAR(10) NOT NULL,
    "renouvellement" BOOLEAN NOT NULL DEFAULT false,
    "avec_caution" BOOLEAN NOT NULL,
    "statut" VARCHAR(12) NOT NULL DEFAULT 'EN_ATTENTE',
    "date_depot" TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "demande_logement_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "attribution" (
    "id" UUID NOT NULL,
    "demande_id" UUID NOT NULL,
    "chambre_id" UUID NOT NULL,
    "date_attribution" TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "date_entree_effective" DATE,
    "date_sortie_prevue" DATE,
    "cles_remises" BOOLEAN NOT NULL DEFAULT false,
    "active" BOOLEAN NOT NULL DEFAULT true,

    CONSTRAINT "attribution_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "etat_des_lieux" (
    "id" UUID NOT NULL,
    "attribution_id" UUID NOT NULL,
    "type" VARCHAR(6) NOT NULL,
    "date_constat" TIMESTAMP(6) NOT NULL,
    "observations" TEXT,
    "retenue_caution" DECIMAL(10,2) NOT NULL DEFAULT 0,

    CONSTRAINT "etat_des_lieux_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "paiement" (
    "id" UUID NOT NULL,
    "reference_paiement" VARCHAR(50) NOT NULL,
    "numero_recu" VARCHAR(30) NOT NULL,
    "etudiant_id" UUID NOT NULL,
    "attribution_id" UUID,
    "type" VARCHAR(10) NOT NULL,
    "montant" DECIMAL(10,2) NOT NULL,
    "periode_concernee" VARCHAR(20) NOT NULL,
    "date_versement" DATE NOT NULL,
    "chemin_pdf" VARCHAR(255),

    CONSTRAINT "paiement_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "quitus" (
    "id" UUID NOT NULL,
    "attribution_id" UUID NOT NULL,
    "numero_quitus" VARCHAR(30) NOT NULL,
    "date_emission" TIMESTAMP(6) NOT NULL,
    "solde_apure" BOOLEAN NOT NULL,
    "etat_sortie_valide" BOOLEAN NOT NULL,
    "montant_restitue" DECIMAL(10,2) NOT NULL DEFAULT 0,
    "montant_retenu" DECIMAL(10,2) NOT NULL DEFAULT 0,
    "chemin_pdf" VARCHAR(255),

    CONSTRAINT "quitus_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "attestation_a_jour" (
    "id" UUID NOT NULL,
    "etudiant_id" UUID NOT NULL,
    "numero_attestation" VARCHAR(30) NOT NULL,
    "annee_concernee" VARCHAR(9) NOT NULL,
    "date_delivrance" DATE NOT NULL,
    "est_valide" BOOLEAN NOT NULL DEFAULT true,

    CONSTRAINT "attestation_a_jour_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "score_risque_retard" (
    "id" UUID NOT NULL,
    "etudiant_id" UUID NOT NULL,
    "echeance" DATE NOT NULL,
    "probabilite_retard" DOUBLE PRECISION NOT NULL,
    "niveau" VARCHAR(10) NOT NULL,
    "version_modele" VARCHAR(20) NOT NULL,
    "date_calcul" TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "score_risque_retard_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "journal_audit" (
    "id" UUID NOT NULL,
    "entite" VARCHAR(50) NOT NULL,
    "entite_id" UUID NOT NULL,
    "action" VARCHAR(20) NOT NULL,
    "auteur_id" UUID NOT NULL,
    "date_action" TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "details" TEXT,

    CONSTRAINT "journal_audit_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "campus_nom_key" ON "campus"("nom");

-- CreateIndex
CREATE UNIQUE INDEX "batiment_campus_id_code_key" ON "batiment"("campus_id", "code");

-- CreateIndex
CREATE INDEX "chambre_statut_idx" ON "chambre"("statut");

-- CreateIndex
CREATE UNIQUE INDEX "chambre_batiment_id_numero_key" ON "chambre"("batiment_id", "numero");

-- CreateIndex
CREATE UNIQUE INDEX "utilisateur_identifiant_key" ON "utilisateur"("identifiant");

-- CreateIndex
CREATE UNIQUE INDEX "utilisateur_email_key" ON "utilisateur"("email");

-- CreateIndex
CREATE UNIQUE INDEX "etudiant_matricule_key" ON "etudiant"("matricule");

-- CreateIndex
CREATE UNIQUE INDEX "demande_logement_reference_suivi_key" ON "demande_logement"("reference_suivi");

-- CreateIndex
CREATE UNIQUE INDEX "attribution_demande_id_key" ON "attribution"("demande_id");

-- CreateIndex
CREATE UNIQUE INDEX "etat_des_lieux_attribution_id_type_key" ON "etat_des_lieux"("attribution_id", "type");

-- CreateIndex
CREATE UNIQUE INDEX "paiement_reference_paiement_key" ON "paiement"("reference_paiement");

-- CreateIndex
CREATE UNIQUE INDEX "paiement_numero_recu_key" ON "paiement"("numero_recu");

-- CreateIndex
CREATE INDEX "paiement_etudiant_id_periode_concernee_idx" ON "paiement"("etudiant_id", "periode_concernee");

-- CreateIndex
CREATE UNIQUE INDEX "quitus_attribution_id_key" ON "quitus"("attribution_id");

-- CreateIndex
CREATE UNIQUE INDEX "quitus_numero_quitus_key" ON "quitus"("numero_quitus");

-- CreateIndex
CREATE UNIQUE INDEX "attestation_a_jour_numero_attestation_key" ON "attestation_a_jour"("numero_attestation");

-- CreateIndex
CREATE INDEX "score_risque_retard_etudiant_id_echeance_idx" ON "score_risque_retard"("etudiant_id", "echeance");

-- AddForeignKey
ALTER TABLE "batiment" ADD CONSTRAINT "batiment_campus_id_fkey" FOREIGN KEY ("campus_id") REFERENCES "campus"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "chambre" ADD CONSTRAINT "chambre_batiment_id_fkey" FOREIGN KEY ("batiment_id") REFERENCES "batiment"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "utilisateur" ADD CONSTRAINT "utilisateur_campus_id_fkey" FOREIGN KEY ("campus_id") REFERENCES "campus"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "etudiant" ADD CONSTRAINT "etudiant_utilisateur_id_fkey" FOREIGN KEY ("utilisateur_id") REFERENCES "utilisateur"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "demande_logement" ADD CONSTRAINT "demande_logement_etudiant_id_fkey" FOREIGN KEY ("etudiant_id") REFERENCES "etudiant"("utilisateur_id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "attribution" ADD CONSTRAINT "attribution_demande_id_fkey" FOREIGN KEY ("demande_id") REFERENCES "demande_logement"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "attribution" ADD CONSTRAINT "attribution_chambre_id_fkey" FOREIGN KEY ("chambre_id") REFERENCES "chambre"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "etat_des_lieux" ADD CONSTRAINT "etat_des_lieux_attribution_id_fkey" FOREIGN KEY ("attribution_id") REFERENCES "attribution"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "paiement" ADD CONSTRAINT "paiement_etudiant_id_fkey" FOREIGN KEY ("etudiant_id") REFERENCES "etudiant"("utilisateur_id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "paiement" ADD CONSTRAINT "paiement_attribution_id_fkey" FOREIGN KEY ("attribution_id") REFERENCES "attribution"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "quitus" ADD CONSTRAINT "quitus_attribution_id_fkey" FOREIGN KEY ("attribution_id") REFERENCES "attribution"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "attestation_a_jour" ADD CONSTRAINT "attestation_a_jour_etudiant_id_fkey" FOREIGN KEY ("etudiant_id") REFERENCES "etudiant"("utilisateur_id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "score_risque_retard" ADD CONSTRAINT "score_risque_retard_etudiant_id_fkey" FOREIGN KEY ("etudiant_id") REFERENCES "etudiant"("utilisateur_id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "journal_audit" ADD CONSTRAINT "journal_audit_auteur_id_fkey" FOREIGN KEY ("auteur_id") REFERENCES "utilisateur"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- ResiGest - SQL à AJOUTER À LA FIN du migration.sql généré par Prisma (migrate dev --create-only)
-- Ce que Prisma ne sait pas décrire dans schema.prisma : CHECK, index partiel, trigger.

-- ===== CHECK =====
ALTER TABLE batiment ADD CONSTRAINT chk_batiment_genre
  CHECK (genre_habituel IN ('FEMININ','MASCULIN'));

ALTER TABLE chambre ADD CONSTRAINT chk_chambre_type
  CHECK (type_chambre IN ('SIMPLE','DOUBLE'));
ALTER TABLE chambre ADD CONSTRAINT chk_chambre_capacite
  CHECK (capacite BETWEEN 1 AND 2);
ALTER TABLE chambre ADD CONSTRAINT chk_chambre_places
  CHECK (places_disponibles >= 0 AND places_disponibles <= capacite);
ALTER TABLE chambre ADD CONSTRAINT chk_chambre_loyer
  CHECK (loyer_mensuel >= 0);
ALTER TABLE chambre ADD CONSTRAINT chk_chambre_statut
  CHECK (statut IN ('LIBRE','ATTRIBUEE','OCCUPEE'));

ALTER TABLE utilisateur ADD CONSTRAINT chk_utilisateur_role
  CHECK (role IN ('ETUDIANT','GESTIONNAIRE_DSG','CONCIERGE','COMPTABLE'));

ALTER TABLE demande_logement ADD CONSTRAINT chk_demande_type
  CHECK (type_chambre_souhaite IN ('SIMPLE','DOUBLE'));
ALTER TABLE demande_logement ADD CONSTRAINT chk_demande_statut
  CHECK (statut IN ('EN_ATTENTE','VALIDEE','ATTRIBUEE','REJETEE','CLOTUREE'));

ALTER TABLE etat_des_lieux ADD CONSTRAINT chk_edl_type
  CHECK (type IN ('ENTREE','SORTIE'));
ALTER TABLE etat_des_lieux ADD CONSTRAINT chk_edl_retenue
  CHECK (retenue_caution >= 0);

ALTER TABLE paiement ADD CONSTRAINT chk_paiement_type
  CHECK (type IN ('LOYER','CAUTION'));
ALTER TABLE paiement ADD CONSTRAINT chk_paiement_montant
  CHECK (montant > 0);

ALTER TABLE quitus ADD CONSTRAINT chk_quitus_restitue
  CHECK (montant_restitue >= 0);
ALTER TABLE quitus ADD CONSTRAINT chk_quitus_retenu
  CHECK (montant_retenu >= 0);

ALTER TABLE score_risque_retard ADD CONSTRAINT chk_score_proba
  CHECK (probabilite_retard BETWEEN 0 AND 1);
ALTER TABLE score_risque_retard ADD CONSTRAINT chk_score_niveau
  CHECK (niveau IN ('FAIBLE','MODERE','ELEVE'));

ALTER TABLE journal_audit ADD CONSTRAINT chk_audit_action
  CHECK (action IN ('CREATION','MODIFICATION','VALIDATION','SUPPRESSION','CONSULTATION'));

-- ===== Index unique partiel : une seule demande active par étudiant et par année (US02) =====
CREATE UNIQUE INDEX uq_demande_active_par_etudiant_annee
  ON demande_logement (etudiant_id, annee_universitaire)
  WHERE statut IN ('EN_ATTENTE','VALIDEE','ATTRIBUEE');

-- ===== journal_audit en ajout seul (ENF-06) : UPDATE et DELETE interdits =====
CREATE FUNCTION interdire_modif_journal_audit() RETURNS trigger AS $$
BEGIN
  RAISE EXCEPTION 'journal_audit est en ajout seul (UPDATE/DELETE interdits)';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_journal_audit_immuable
  BEFORE UPDATE OR DELETE ON journal_audit
  FOR EACH ROW EXECUTE FUNCTION interdire_modif_journal_audit();
