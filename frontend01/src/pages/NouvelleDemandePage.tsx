// import { useState, type FormEvent } from 'react';
// import { Link } from 'react-router-dom';
// import { Logo2iE } from '../components/Logo2iE';
// 
// export function NouvelleDemandePage() {
//   const [annee, setAnnee] = useState<'2026-2027' | '2027-2028'>('2026-2027');
//   const [roomType, setRoomType] = useState<'simple' | 'double'>('double');
//   const [renouvellement, setRenouvellement] = useState(false);
//   const [avecCaution, setAvecCaution] = useState(true);
//   const [submittedSuccess, setSubmittedSuccess] = useState(false);
// 
//   const hasActiveRequestError = annee === '2026-2027';
// 
//   const handleSubmit = (e: FormEvent) => {
//     e.preventDefault();
//     if (hasActiveRequestError) {
//       return;
//     }
//     setSubmittedSuccess(true);
//   };
// 
//   return (
//     <div className="min-h-screen flex flex-col max-w-md mx-auto bg-surface">
//       {/* Task Flow Header */}
//       <header className="sticky top-0 z-20 bg-surface-container border-b border-outline-variant px-gutter-md py-3 flex items-center gap-gutter-sm">
//         <Link
//           to="/ma-demande"
//           aria-label="Retour à Ma demande"
//           className="inline-flex items-center justify-center w-9 h-9 rounded text-on-surface hover:bg-surface-container-high"
//         >
//           <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
//             arrow_back
//           </span>
//         </Link>
//         <div className="flex-1">
//           <h1 className="font-title text-title-md text-on-surface">Demande de logement</h1>
//           <p className="font-body text-body-sm text-on-surface-variant">Campus Ouagadougou · 2iE</p>
//         </div>
//         <Logo2iE />
//       </header>
// 
//       {/* Form Content */}
//       <main className="flex-1 px-gutter-md py-gutter-lg flex flex-col gap-gutter-lg">
//         {/* Inline Error Alert Banner */}
//         {hasActiveRequestError && (
//           <div
//             role="alert"
//             className="rounded bg-error-container border border-error/30 p-gutter-md flex items-start gap-gutter-sm"
//           >
//             <span
//               className="material-symbols-outlined text-[20px] text-error shrink-0 mt-0.5"
//               aria-hidden="true"
//             >
//               error
//             </span>
//             <div className="flex flex-col gap-0.5">
//               <p className="font-label text-label-lg text-on-error-container">Envoi bloqué</p>
//               <p className="font-body text-body-sm text-on-error-container">
//                 Vous avez déjà une demande active pour cette année.
//               </p>
//             </div>
//           </div>
//         )}
// 
//         {submittedSuccess && !hasActiveRequestError && (
//           <div
//             role="status"
//             className="rounded bg-success-container border border-success/30 p-gutter-md flex items-start gap-gutter-sm"
//           >
//             <span
//               className="material-symbols-outlined text-[20px] text-success shrink-0 mt-0.5"
//               aria-hidden="true"
//             >
//               check_circle
//             </span>
//             <div className="flex flex-col gap-0.5">
//               <p className="font-label text-label-lg text-on-success-container">
//                 Demande enregistrée
//               </p>
//               <p className="font-body text-body-sm text-on-success-container">
//                 Votre demande pour l&apos;année {annee} ({roomType === 'simple' ? 'Simple' : 'Double'})
//                 a bien été transmise.
//               </p>
//             </div>
//           </div>
//         )}
// 
//         <form
//           className="bg-surface-container rounded border border-outline-variant shadow-sm p-gutter-md flex flex-col gap-gutter-lg"
//           onSubmit={handleSubmit}
//         >
//           {/* Année universitaire (with inline field error) */}
//           <label className="flex flex-col gap-1.5">
//             <span className="font-label text-label-md text-on-surface">Année universitaire</span>
//             <select
//               value={annee}
//               onChange={(e) => {
//                 setAnnee(e.target.value as '2026-2027' | '2027-2028');
//                 setSubmittedSuccess(false);
//               }}
//               aria-invalid={hasActiveRequestError}
//               aria-describedby={hasActiveRequestError ? 'annee-error' : undefined}
//               className={
//                 hasActiveRequestError
//                   ? 'w-full rounded border border-error bg-surface-container px-3 py-2.5 font-body text-body-md text-on-surface focus:border-error focus:ring-2 focus:ring-error/20 focus:outline-none'
//                   : 'w-full rounded border border-outline bg-surface-container px-3 py-2.5 font-body text-body-md text-on-surface focus:border-primary focus:ring-2 focus:ring-primary/20 focus:outline-none'
//               }
//             >
//               <option value="2026-2027">2026–2027</option>
//               <option value="2027-2028">2027–2028</option>
//             </select>
//             {hasActiveRequestError && (
//               <span id="annee-error" className="font-body text-body-sm text-error">
//                 Vous avez déjà une demande active pour cette année.
//               </span>
//             )}
//           </label>
// 
//           {/* Type de chambre souhaité */}
//           <fieldset className="flex flex-col gap-gutter-sm">
//             <legend className="font-label text-label-md text-on-surface mb-1">
//               Type de chambre souhaité
//             </legend>
//             <div className="grid grid-cols-2 gap-gutter-sm">
//               <label className="cursor-pointer">
//                 <input
//                   type="radio"
//                   name="room_type"
//                   value="simple"
//                   checked={roomType === 'simple'}
//                   onChange={() => setRoomType('simple')}
//                   className="peer sr-only"
//                 />
//                 <div className="rounded border border-outline bg-surface-container p-3 flex flex-col gap-0.5 peer-checked:border-primary peer-checked:bg-primary-container/50 transition-colors">
//                   <span className="font-label text-label-lg text-on-surface">Simple</span>
//                   <span className="font-body text-body-sm text-on-surface-variant tabular-nums">
//                     75 000 FCFA/mois
//                   </span>
//                 </div>
//               </label>
// 
//               <label className="cursor-pointer">
//                 <input
//                   type="radio"
//                   name="room_type"
//                   value="double"
//                   checked={roomType === 'double'}
//                   onChange={() => setRoomType('double')}
//                   className="peer sr-only"
//                 />
//                 <div className="rounded border border-outline bg-surface-container p-3 flex flex-col gap-0.5 peer-checked:border-primary peer-checked:bg-primary-container/50 transition-colors">
//                   <span className="font-label text-label-lg text-on-surface">Double</span>
//                   <span className="font-body text-body-sm text-on-surface-variant tabular-nums">
//                     60 000 FCFA/mois
//                   </span>
//                 </div>
//               </label>
//             </div>
//           </fieldset>
// 
//           {/* Toggles */}
//           <div className="flex flex-col gap-gutter-md pt-gutter-sm border-t border-outline-variant">
//             {/* Renouvellement toggle */}
//             <div className="flex items-center justify-between gap-gutter-md">
//               <div>
//                 <p className="font-label text-label-lg text-on-surface">Renouvellement</p>
//                 <p className="font-body text-body-sm text-on-surface-variant">
//                   Reconduction de votre logement actuel
//                 </p>
//               </div>
//               <label className="relative inline-flex items-center cursor-pointer shrink-0">
//                 <input
//                   type="checkbox"
//                   checked={renouvellement}
//                   onChange={(e) => setRenouvellement(e.target.checked)}
//                   className="sr-only peer"
//                 />
//                 <div className="w-11 h-6 bg-closed-container rounded-full peer peer-checked:bg-primary transition-colors after:content-[''] after:absolute after:top-0.5 after:left-0.5 after:bg-surface-container after:rounded-full after:h-5 after:w-5 after:transition-transform peer-checked:after:translate-x-5" />
//               </label>
//             </div>
// 
//             {/* Avec caution toggle */}
//             <div className="flex items-center justify-between gap-gutter-md">
//               <div>
//                 <p className="font-label text-label-lg text-on-surface">Avec caution</p>
//                 <p className="font-body text-body-sm text-on-surface-variant">
//                   Inclure le dépôt de garantie (50 000 FCFA)
//                 </p>
//               </div>
//               <label className="relative inline-flex items-center cursor-pointer shrink-0">
//                 <input
//                   type="checkbox"
//                   checked={avecCaution}
//                   onChange={(e) => setAvecCaution(e.target.checked)}
//                   className="sr-only peer"
//                 />
//                 <div className="w-11 h-6 bg-closed-container rounded-full peer peer-checked:bg-primary transition-colors after:content-[''] after:absolute after:top-0.5 after:left-0.5 after:bg-surface-container after:rounded-full after:h-5 after:w-5 after:transition-transform peer-checked:after:translate-x-5" />
//               </label>
//             </div>
//           </div>
// 
//           {/* Submit Button */}
//           <button
//             type="submit"
//             className="w-full mt-2 inline-flex items-center justify-center gap-gutter-sm px-gutter-md py-3 rounded bg-primary text-on-primary hover:bg-primary-hover transition-colors duration-state-change ease-state-change shadow-sm cursor-pointer"
//           >
//             <span className="font-label text-label-lg">Envoyer la demande</span>
//           </button>
//         </form>
//       </main>
//     </div>
//   );
// }
// 