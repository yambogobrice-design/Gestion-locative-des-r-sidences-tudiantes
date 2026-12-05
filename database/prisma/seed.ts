import "dotenv/config";
import { PrismaPg } from "@prisma/adapter-pg";
import { PrismaClient } from "../generated/prisma/client";

const connectionString = process.env.DATABASE_URL;
if (!connectionString) {
  throw new Error("DATABASE_URL manquant dans .env");
}

const adapter = new PrismaPg({ connectionString });
const prisma = new PrismaClient({ adapter });

async function main() {
  const campus = await prisma.campus.upsert({
    where: { nom: "Ouagadougou" },
    update: {
      localisation: "Rue de l'Université, Ouagadougou, Burkina Faso",
    },
    create: {
      nom: "Ouagadougou",
      localisation: "Rue de l'Université, Ouagadougou, Burkina Faso",
    },
  });

  console.log(`Seed minimal OK : campus "${campus.nom}" (${campus.id})`);
}

main()
  .catch((err) => {
    console.error("Erreur lors du seed :", err);
    process.exitCode = 1;
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
