// import { NavLink } from 'react-router-dom';
// 
// const TABS = [
//   { to: '/ma-demande', label: 'Ma demande', icon: 'description' },
//   { to: '/mon-solde', label: 'Mon solde', icon: 'account_balance_wallet' },
//   { to: '/profil', label: 'Profil', icon: 'person' },
// ] as const;
// 
// export function BottomTabBar() {
//   return (
//     <nav
//       aria-label="Navigation étudiant"
//       className="fixed bottom-0 left-0 right-0 max-w-md mx-auto z-20 bg-surface-container border-t border-outline-variant px-gutter-md py-2 grid grid-cols-3"
//     >
//       {TABS.map((tab) => (
//         <NavLink
//           key={tab.to}
//           to={tab.to}
//           className={({ isActive }) =>
//             isActive
//               ? 'flex flex-col items-center justify-center gap-0.5 py-1 rounded text-primary bg-primary-container/50'
//               : 'flex flex-col items-center justify-center gap-0.5 py-1 rounded text-on-surface-variant hover:text-on-surface'
//           }
//         >
//           {({ isActive }) => (
//             <>
//               <span
//                 className="material-symbols-outlined text-[22px]"
//                 style={isActive ? { fontVariationSettings: "'FILL' 1" } : undefined}
//                 aria-hidden="true"
//               >
//                 {tab.icon}
//               </span>
//               <span className="font-label text-label-sm">{tab.label}</span>
//             </>
//           )}
//         </NavLink>
//       ))}
//     </nav>
//   );
// }
// 