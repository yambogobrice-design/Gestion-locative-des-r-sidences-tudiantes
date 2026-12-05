// import { useNavigate } from 'react-router-dom';
// import { BottomTabBar } from '../components/BottomTabBar';
// import { MobileHeader } from '../components/MobileHeader';
// 
// export function MaDemandePage() {
//   const navigate = useNavigate();
// 
//   return (
//     <div className="min-h-screen flex flex-col max-w-md mx-auto bg-surface">
//       <MobileHeader />
// 
//       {/* Main Content */}
//       <main className="flex-1 px-gutter-md py-gutter-lg pb-24 flex flex-col gap-gutter-md">
//         <div className="flex items-center justify-between">
//           <h1 className="font-headline text-headline-lg-mobile text-on-surface">Ma demande</h1>
//           <span className="font-body text-body-sm text-on-surface-variant">2026–2027</span>
//         </div>
// 
//         {/* Notification Banner */}
//         <div
//           role="status"
//           className="rounded bg-primary-container border border-primary/20 p-gutter-md flex items-start gap-gutter-sm"
//         >
//           <span
//             className="material-symbols-outlined text-[20px] text-primary shrink-0 mt-0.5"
//             aria-hidden="true"
//           >
//             info
//           </span>
//           <div className="flex flex-col gap-0.5">
//             <p className="font-label text-label-lg text-on-primary-container">
//               Dossier validé par la DSG
//             </p>
//             <p className="font-body text-body-sm text-on-primary-container">
//               Votre demande a été validée. L&apos;attribution de votre chambre est en cours de
//               traitement par le gestionnaire.
//             </p>
//           </div>
//         </div>
// 
//         {/* Request Summary Card */}
//         <article className="bg-surface-container rounded border border-outline-variant shadow-sm p-gutter-md flex flex-col gap-gutter-md">
//           <header className="flex items-start justify-between gap-gutter-sm pb-gutter-sm border-b border-outline-variant">
//             <div>
//               <p className="font-body text-body-sm text-on-surface-variant">Référence de dossier</p>
//               <h2 className="font-mono text-title-md text-on-surface mt-0.5">DEM-2026-0142</h2>
//             </div>
//             <span
//               role="status"
//               className="inline-flex items-center px-2.5 py-1 rounded-full bg-success-container text-on-success-container font-label text-label-sm"
//             >
//               Validée
//             </span>
//           </header>
// 
//           {/* Status Stepper: En attente > Validée > Attribuée */}
//           <div className="py-gutter-xs" aria-label="Progression de la demande">
//             <div className="grid grid-cols-3 items-start gap-gutter-xs">
//               {/* Step 1: Completed */}
//               <div className="flex flex-col items-center text-center gap-1.5">
//                 <div className="w-7 h-7 rounded-full bg-success text-on-success flex items-center justify-center">
//                   <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
//                     check
//                   </span>
//                 </div>
//                 <span className="font-label text-label-sm text-on-surface">En attente</span>
//               </div>
// 
//               {/* Step 2: Current Active */}
//               <div className="flex flex-col items-center text-center gap-1.5">
//                 <div className="w-7 h-7 rounded-full bg-success text-on-success ring-4 ring-success-container flex items-center justify-center">
//                   <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
//                     check
//                   </span>
//                 </div>
//                 <span className="font-label text-label-sm text-success">Validée</span>
//               </div>
// 
//               {/* Step 3: Upcoming */}
//               <div className="flex flex-col items-center text-center gap-1.5">
//                 <div className="w-7 h-7 rounded-full bg-surface-container-high border border-outline text-on-surface-variant flex items-center justify-center">
//                   <span className="font-label text-label-sm">3</span>
//                 </div>
//                 <span className="font-label text-label-sm text-on-surface-variant">Attribuée</span>
//               </div>
//             </div>
//           </div>
// 
//           {/* Details Grid */}
//           <div className="grid grid-cols-2 gap-gutter-md pt-gutter-sm border-t border-outline-variant">
//             <div>
//               <p className="font-body text-body-sm text-on-surface-variant">Type souhaité</p>
//               <p className="font-label text-label-lg text-on-surface mt-0.5">Chambre double</p>
//             </div>
//             <div>
//               <p className="font-body text-body-sm text-on-surface-variant">Campus</p>
//               <p className="font-label text-label-lg text-on-surface mt-0.5">Ouagadougou</p>
//             </div>
//             <div>
//               <p className="font-body text-body-sm text-on-surface-variant">Date de dépôt</p>
//               <p className="font-label text-label-lg text-on-surface tabular-nums mt-0.5">
//                 18/11/2026
//               </p>
//             </div>
//             <div>
//               <p className="font-body text-body-sm text-on-surface-variant">Renouvellement</p>
//               <p className="font-label text-label-lg text-on-surface mt-0.5">Non (nouvelle)</p>
//             </div>
//           </div>
//         </article>
// 
//         {/* Primary Action Button */}
//         <button
//           type="button"
//           onClick={() => navigate('/demande/nouvelle')}
//           className="w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-md py-3 rounded bg-primary text-on-primary hover:bg-primary-hover transition-colors duration-state-change ease-state-change shadow-sm cursor-pointer"
//         >
//           <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
//             add
//           </span>
//           <span className="font-label text-label-lg">Déposer une nouvelle demande</span>
//         </button>
//       </main>
// 
//       <BottomTabBar />
//     </div>
//   );
// }
// 