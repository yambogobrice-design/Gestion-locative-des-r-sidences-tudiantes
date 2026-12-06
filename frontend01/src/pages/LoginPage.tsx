// import { useState, type FormEvent } from 'react';
// import { useNavigate } from 'react-router-dom';
// import { Logo2iE } from '../components/Logo2iE';
// 
// export function LoginPage() {
//   const navigate = useNavigate();
//   const [identifiant, setIdentifiant] = useState('2iE-24-0312');
//   const [password, setPassword] = useState('••••••••');
//   const [showPassword, setShowPassword] = useState(false);
//   const [error, setError] = useState<string | null>(null);
// 
//   const handleSubmit = (e: FormEvent) => {
//     e.preventDefault();
//     if (!identifiant.trim() || !password.trim()) {
//       setError('Veuillez renseigner votre identifiant et votre mot de passe.');
//       return;
//     }
//     setError(null);
//     navigate('/ma-demande');
//   };
// 
//   return (
//     <div className="min-h-screen flex flex-col justify-between px-gutter-lg py-gutter-xl bg-surface">
//       {/* Top institutional bar */}
//       <header className="max-w-5xl w-full mx-auto flex items-center justify-between">
//         <div className="flex items-center gap-gutter-sm">
//           <Logo2iE className="h-10 w-10" />
//           <div>
//             <p className="font-title text-title-md text-primary leading-tight">ResiGest</p>
//             <p className="font-body text-body-sm text-on-surface-variant leading-tight">
//               Résidences étudiantes · 2iE
//             </p>
//           </div>
//         </div>
//         <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-primary-container text-on-primary-container font-label text-label-md">
//           <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
//             school
//           </span>
//           Campus Ouagadougou
//         </span>
//       </header>
// 
//       {/* Centered Login Card */}
//       <main className="w-full max-w-md mx-auto my-gutter-xl">
//         <div className="bg-surface-container rounded-lg border border-outline-variant shadow-sm p-gutter-lg sm:p-gutter-xl flex flex-col gap-gutter-lg">
//           <div className="flex flex-col gap-1">
//             <h1 className="font-headline text-headline-lg text-on-surface">Connexion</h1>
//             <p className="font-body text-body-md text-on-surface-variant">
//               Connectez-vous avec votre matricule ou identifiant institutionnel 2iE.
//             </p>
//           </div>
// 
//           {error && (
//             <div
//               role="alert"
//               className="rounded bg-error-container border border-error/30 p-gutter-md flex items-start gap-gutter-sm"
//             >
//               <span
//                 className="material-symbols-outlined text-[20px] text-error shrink-0 mt-0.5"
//                 aria-hidden="true"
//               >
//                 error
//               </span>
//               <p className="font-body text-body-sm text-on-error-container">{error}</p>
//             </div>
//           )}
// 
//           <form onSubmit={handleSubmit} className="flex flex-col gap-gutter-md">
//             <label className="flex flex-col gap-1.5">
//               <span className="font-label text-label-md text-on-surface">
//                 Identifiant ou matricule
//               </span>
//               <input
//                 type="text"
//                 value={identifiant}
//                 onChange={(e) => setIdentifiant(e.target.value)}
//                 placeholder="ex. 2iE-24-0312"
//                 autoComplete="username"
//                 className="w-full rounded border border-outline bg-surface-container px-3 py-2.5 font-mono text-body-md text-on-surface placeholder:text-on-surface-variant focus:border-primary focus:ring-2 focus:ring-primary/20 focus:outline-none"
//               />
//             </label>
// 
//             <label className="flex flex-col gap-1.5">
//               <span className="font-label text-label-md text-on-surface">Mot de passe</span>
//               <div className="relative">
//                 <input
//                   type={showPassword ? 'text' : 'password'}
//                   value={password}
//                   onChange={(e) => setPassword(e.target.value)}
//                   placeholder="Entrez votre mot de passe"
//                   autoComplete="current-password"
//                   className="w-full rounded border border-outline bg-surface-container px-3 py-2.5 pr-10 font-body text-body-md text-on-surface placeholder:text-on-surface-variant focus:border-primary focus:ring-2 focus:ring-primary/20 focus:outline-none"
//                 />
//                 <button
//                   type="button"
//                   onClick={() => setShowPassword((prev) => !prev)}
//                   aria-label={showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
//                   className="absolute inset-y-0 right-0 px-3 flex items-center text-on-surface-variant hover:text-on-surface"
//                 >
//                   <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
//                     {showPassword ? 'visibility_off' : 'visibility'}
//                   </span>
//                 </button>
//               </div>
//             </label>
// 
//             <div className="flex items-center justify-between text-body-sm">
//               <label className="inline-flex items-center gap-2 cursor-pointer text-on-surface-variant">
//                 <input
//                   type="checkbox"
//                   defaultChecked
//                   className="rounded border-outline text-primary focus:ring-primary/20"
//                 />
//                 <span>Rester connecté</span>
//               </label>
//               <button
//                 type="button"
//                 className="font-label text-label-md text-primary hover:underline"
//               >
//                 Mot de passe oublié ?
//               </button>
//             </div>
// 
//             <button
//               type="submit"
//               className="w-full mt-2 inline-flex items-center justify-center gap-gutter-sm px-gutter-md py-3 rounded bg-primary text-on-primary hover:bg-primary-hover transition-colors duration-state-change ease-state-change shadow-sm cursor-pointer"
//             >
//               <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
//                 login
//               </span>
//               <span className="font-label text-label-lg">Se connecter</span>
//             </button>
//           </form>
// 
//           <div className="pt-gutter-md border-t border-outline-variant flex items-center justify-between text-body-sm text-on-surface-variant">
//             <span>Espace démo étudiant</span>
//             <button
//               type="button"
//               onClick={() => navigate('/ma-demande')}
//               className="font-label text-label-md text-primary hover:underline cursor-pointer"
//             >
//               Accéder directement →
//             </button>
//           </div>
//         </div>
//       </main>
// 
//       {/* Institutional Footer */}
//       <footer className="max-w-5xl w-full mx-auto flex flex-col sm:flex-row items-center justify-between gap-gutter-sm text-body-sm text-on-surface-variant">
//         <p>© 2026 ResiGest · Institut 2iE — Direction des Services Généraux (DSG)</p>
//         <p className="font-mono text-mono-sm">Année académique 2026–2027</p>
//       </footer>
//     </div>
//   );
// }
// 