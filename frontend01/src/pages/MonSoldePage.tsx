// import { useState } from 'react';
// import { BottomTabBar } from '../components/BottomTabBar';
// import { MobileHeader } from '../components/MobileHeader';
// 
// interface PaymentItem {
//   id: string;
//   label: string;
//   badge: string;
//   badgeType: 'loyer' | 'caution';
//   date: string;
//   amount: string;
// }
// 
// const PAYMENTS: PaymentItem[] = [
//   {
//     id: 'recu-nov',
//     label: 'Loyer · Novembre',
//     badge: 'Loyer',
//     badgeType: 'loyer',
//     date: '04/11/2026',
//     amount: '60 000 FCFA',
//   },
//   {
//     id: 'recu-oct',
//     label: 'Loyer · Octobre',
//     badge: 'Loyer',
//     badgeType: 'loyer',
//     date: '03/10/2026',
//     amount: '60 000 FCFA',
//   },
//   {
//     id: 'recu-sep',
//     label: 'Loyer · Septembre',
//     badge: 'Loyer',
//     badgeType: 'loyer',
//     date: '05/09/2026',
//     amount: '60 000 FCFA',
//   },
//   {
//     id: 'recu-caution',
//     label: 'Dépôt de garantie',
//     badge: 'Caution',
//     badgeType: 'caution',
//     date: '01/09/2026',
//     amount: '50 000 FCFA',
//   },
// ];
// 
// export function MonSoldePage() {
//   const [downloadedId, setDownloadedId] = useState<string | null>(null);
// 
//   const handleDownloadReceipt = (id: string) => {
//     setDownloadedId(id);
//     setTimeout(() => {
//       setDownloadedId((current) => (current === id ? null : current));
//     }, 2500);
//   };
// 
//   return (
//     <div className="min-h-screen flex flex-col max-w-md mx-auto bg-surface">
//       <MobileHeader />
// 
//       {/* Main Content */}
//       <main className="flex-1 px-gutter-md py-gutter-lg pb-24 flex flex-col gap-gutter-lg">
//         <div className="flex items-center justify-between">
//           <h1 className="font-headline text-headline-lg-mobile text-on-surface">Mon solde</h1>
//           <span className="font-body text-body-sm text-on-surface-variant">2026–2027</span>
//         </div>
// 
//         {/* 3 Summary Cards */}
//         <section aria-label="Résumé financier" className="grid grid-cols-1 gap-gutter-sm">
//           <div className="grid grid-cols-2 gap-gutter-sm">
//             {/* Payé */}
//             <article className="bg-surface-container rounded border border-outline-variant shadow-sm p-gutter-md flex flex-col gap-1">
//               <div className="flex items-center justify-between">
//                 <span className="font-body text-body-sm text-on-surface-variant">Payé</span>
//                 <span className="inline-flex items-center px-2 py-0.5 rounded-full bg-success-container text-on-success-container font-label text-label-sm">
//                   À jour
//                 </span>
//               </div>
//               <p className="font-headline text-headline-lg-mobile text-on-surface tabular-nums">
//                 180 000 <span className="font-label text-label-md text-on-surface-variant">FCFA</span>
//               </p>
//             </article>
// 
//             {/* Restant */}
//             <article className="bg-surface-container rounded border border-outline-variant shadow-sm p-gutter-md flex flex-col gap-1">
//               <div className="flex items-center justify-between">
//                 <span className="font-body text-body-sm text-on-surface-variant">Restant</span>
//                 <span className="inline-flex items-center px-2 py-0.5 rounded-full bg-warning-container text-on-warning-container font-label text-label-sm">
//                   À régler
//                 </span>
//               </div>
//               <p className="font-headline text-headline-lg-mobile text-on-surface tabular-nums">
//                 60 000 <span className="font-label text-label-md text-on-surface-variant">FCFA</span>
//               </p>
//             </article>
//           </div>
// 
//           {/* Caution */}
//           <article className="bg-primary-container/50 rounded border border-primary/20 p-gutter-md flex items-center justify-between">
//             <div className="flex items-center gap-gutter-sm">
//               <span className="material-symbols-outlined text-[20px] text-primary" aria-hidden="true">
//                 shield
//               </span>
//               <div>
//                 <p className="font-body text-body-sm text-on-primary-container">Caution déposée</p>
//                 <p className="font-title text-title-md text-on-primary-container tabular-nums">
//                   50 000 FCFA
//                 </p>
//               </div>
//             </div>
//             <span className="inline-flex items-center px-2.5 py-0.5 rounded-full bg-success-container text-on-success-container font-label text-label-sm">
//               Validée
//             </span>
//           </article>
//         </section>
// 
//         {/* List of Payments */}
//         <section aria-label="Historique des paiements" className="flex flex-col gap-gutter-sm">
//           <div className="flex items-center justify-between">
//             <h2 className="font-title text-title-md text-on-surface">Historique des paiements</h2>
//             <span className="font-body text-body-sm text-on-surface-variant">
//               {PAYMENTS.length} opérations
//             </span>
//           </div>
// 
//           <div className="bg-surface-container rounded border border-outline-variant shadow-sm divide-y divide-outline-variant">
//             {PAYMENTS.map((payment) => (
//               <div
//                 key={payment.id}
//                 className="p-gutter-md flex items-center justify-between gap-gutter-sm"
//               >
//                 <div className="flex flex-col gap-0.5">
//                   <div className="flex items-center gap-gutter-xs">
//                     <span className="font-label text-label-lg text-on-surface">
//                       {payment.label}
//                     </span>
//                     <span
//                       className={
//                         payment.badgeType === 'loyer'
//                           ? 'inline-flex items-center px-2 py-0.5 rounded-full bg-success-container text-on-success-container font-label text-label-sm'
//                           : 'inline-flex items-center px-2 py-0.5 rounded-full bg-primary-container text-on-primary-container font-label text-label-sm'
//                       }
//                     >
//                       {payment.badge}
//                     </span>
//                   </div>
//                   <span className="font-body text-body-sm text-on-surface-variant tabular-nums">
//                     {payment.date}
//                   </span>
//                 </div>
//                 <div className="flex flex-col items-end gap-1">
//                   <span className="font-title text-title-md text-on-surface tabular-nums">
//                     {payment.amount}
//                   </span>
//                   <button
//                     type="button"
//                     onClick={() => handleDownloadReceipt(payment.id)}
//                     className="inline-flex items-center gap-1 font-label text-label-md text-primary hover:underline cursor-pointer"
//                   >
//                     <span className="material-symbols-outlined text-[15px]" aria-hidden="true">
//                       {downloadedId === payment.id ? 'check_circle' : 'picture_as_pdf'}
//                     </span>
//                     <span>
//                       {downloadedId === payment.id ? 'Reçu téléchargé' : 'Reçu PDF'}
//                     </span>
//                   </button>
//                 </div>
//               </div>
//             ))}
//           </div>
//         </section>
//       </main>
// 
//       <BottomTabBar />
//     </div>
//   );
// }
// 