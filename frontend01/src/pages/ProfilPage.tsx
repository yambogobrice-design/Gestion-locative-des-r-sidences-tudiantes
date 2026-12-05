// import { useNavigate } from 'react-router-dom';
// import { BottomTabBar } from '../components/BottomTabBar';
// import { MobileHeader } from '../components/MobileHeader';
// 
// export function ProfilPage() {
//   const navigate = useNavigate();
// 
//   return (
//     <div className="min-h-screen flex flex-col max-w-md mx-auto bg-surface">
//       <MobileHeader />
// 
//       <main className="flex-1 px-gutter-md py-gutter-lg pb-24 flex flex-col gap-gutter-md">
//         <div className="flex items-center justify-between">
//           <h1 className="font-headline text-headline-lg-mobile text-on-surface">Profil</h1>
//           <span className="font-body text-body-sm text-on-surface-variant">2026–2027</span>
//         </div>
// 
//         <article className="bg-surface-container rounded border border-outline-variant shadow-sm p-gutter-md flex flex-col gap-gutter-md">
//           <div className="flex items-center gap-gutter-md pb-gutter-sm border-b border-outline-variant">
//             <div className="w-12 h-12 rounded-full bg-primary-container text-on-primary-container flex items-center justify-center font-title text-title-md">
//               AO
//             </div>
//             <div>
//               <h2 className="font-title text-title-md text-on-surface">Awa Ouédraogo</h2>
//               <p className="font-mono text-mono-sm text-on-surface-variant">2iE-24-0312</p>
//             </div>
//           </div>
// 
//           <div className="grid grid-cols-2 gap-gutter-md">
//             <div>
//               <p className="font-body text-body-sm text-on-surface-variant">Campus</p>
//               <p className="font-label text-label-lg text-on-surface mt-0.5">Ouagadougou</p>
//             </div>
//             <div>
//               <p className="font-body text-body-sm text-on-surface-variant">Statut accès</p>
//               <span className="inline-flex items-center px-2 py-0.5 rounded-full bg-success-container text-on-success-container font-label text-label-sm mt-1">
//                 Autorisé
//               </span>
//             </div>
//             <div className="col-span-2">
//               <p className="font-body text-body-sm text-on-surface-variant">E-mail institutionnel</p>
//               <p className="font-label text-label-lg text-on-surface mt-0.5">
//                 awa.ouedraogo@2ie-edu.org
//               </p>
//             </div>
//           </div>
//         </article>
// 
//         <button
//           type="button"
//           onClick={() => navigate('/connexion')}
//           className="w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-md py-3 rounded border border-outline bg-surface-container text-error hover:bg-error-container/40 transition-colors duration-state-change ease-state-change cursor-pointer"
//         >
//           <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
//             logout
//           </span>
//           <span className="font-label text-label-lg">Se déconnecter</span>
//         </button>
//       </main>
// 
//       <BottomTabBar />
//     </div>
//   );
// }
// 