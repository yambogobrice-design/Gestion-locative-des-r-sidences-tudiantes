"use client";

import React, { useEffect, useRef } from "react";

export default function Modal({
  open,
  onClose,
  title,
  children,
  footer,
}: {
  open: boolean;
  onClose: () => void;
  title: React.ReactNode;
  children: React.ReactNode;
  footer?: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
    // Page masquée (navigation conservée par cacheComponents) ou démontée : un dialog
    // modal resté ouvert rendrait inerte tout le reste du document.
    return () => {
      if (d.open) d.close();
    };
  }, [open]);

  return (
    <dialog
      ref={ref}
      className="modal"
      // L'événement close arrive après coup : on l'ignore si le dialog a été rouvert entre-temps
      // (double exécution des effets en mode strict).
      onClose={() => {
        if (!ref.current?.open) onClose();
      }}
    >
      {/* Plein écran : la fenêtre recouvre toute la page */}
      <div className="modal-box flex h-full max-h-none w-full max-w-none flex-col rounded-none p-0">
        <div className="flex items-center justify-between border-b border-base-300 px-5 py-4">
          <h3 className="text-lg font-semibold">{title}</h3>
          <button className="btn btn-ghost btn-sm btn-circle" onClick={onClose} aria-label="Fermer">
            ✕
          </button>
        </div>
        <div className="flex-1 overflow-y-auto px-5 py-4 lg:px-8">{children}</div>
        {footer && <div className="flex flex-wrap justify-end gap-2 border-t border-base-300 px-5 py-3">{footer}</div>}
      </div>
      <form method="dialog" className="modal-backdrop">
        <button>Fermer</button>
      </form>
    </dialog>
  );
}
