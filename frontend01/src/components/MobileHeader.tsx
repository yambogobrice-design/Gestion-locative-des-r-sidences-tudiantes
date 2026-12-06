// import { Logo2iE } from './Logo2iE';
// 
// interface MobileHeaderProps {
//   studentName?: string;
//   matricule?: string;
//   roleLabel?: string;
// }
// 
// export function MobileHeader({
//   studentName = 'Awa Ouédraogo',
//   matricule = '2iE-24-0312',
//   roleLabel = 'Étudiant',
// }: MobileHeaderProps) {
//   return (
//     <header className="sticky top-0 z-20 bg-surface-container border-b border-outline-variant px-gutter-md py-3 flex items-center justify-between">
//       <div className="flex items-center gap-gutter-sm">
//         <Logo2iE />
//         <div>
//           <p className="font-title text-title-md text-primary leading-tight">ResiGest</p>
//           <p className="font-body text-body-sm text-on-surface-variant leading-tight">
//             {studentName} · <span className="font-mono text-mono-sm">{matricule}</span>
//           </p>
//         </div>
//       </div>
//       <span className="inline-flex items-center px-2.5 py-0.5 rounded-full bg-primary-container text-on-primary-container font-label text-label-sm">
//         {roleLabel}
//       </span>
//     </header>
//   );
// }
// 