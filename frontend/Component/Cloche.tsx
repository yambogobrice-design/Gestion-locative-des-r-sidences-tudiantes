"use client";

import { formatDate } from "@/lib/data";
import { useResiGest } from "@/lib/store";
import Icon from "./Icon";

/** Cloche de notifications : liste déroulante des dernières notifications, marquage global comme lu. */
export default function Cloche() {
  const { etat, dispatch } = useResiGest();
  const nonLues = etat.notifications.filter((n) => !n.lu).length;

  return (
    <div className="dropdown dropdown-end">
      <button tabIndex={0} className="btn btn-ghost btn-sm btn-square" title="Notifications" aria-label="Notifications">
        <span className="indicator">
          <Icon name="bell" className="size-5" />
          {nonLues > 0 && <span className="badge badge-error badge-xs indicator-item">{nonLues}</span>}
        </span>
      </button>
      <div tabIndex={0} className="dropdown-content z-50 mt-2 w-80 rounded-box border border-base-300 bg-base-100 p-3 shadow-xl">
        <div className="flex items-center justify-between gap-2">
          <p className="mb-2 text-sm font-semibold">Notifications</p>
          {nonLues > 0 && (
            <button className="btn btn-ghost btn-xs" onClick={() => dispatch({ type: "marquerNotifsLues" })}>
              Tout marquer comme lu
            </button>
          )}
        </div>
        <ul className="max-h-72 space-y-2 overflow-y-auto">
          {etat.notifications.length === 0 ? (
            <li className="text-sm text-base-content/60">Aucune notification.</li>
          ) : (
            etat.notifications.slice(0, 15).map((n) => (
              <li key={n.id} className={`flex gap-2 rounded-lg p-2 text-sm ${n.lu ? "" : "bg-primary/5"}`}>
                <span className={`mt-1.5 size-2 shrink-0 rounded-full ${n.lu ? "bg-base-300" : "bg-primary"}`} />
                <div>
                  <p>{n.message}</p>
                  <p className="text-xs text-base-content/60">{formatDate(n.cree_le)}</p>
                </div>
              </li>
            ))
          )}
        </ul>
      </div>
    </div>
  );
}
