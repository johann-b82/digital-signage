import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../api";

export function DevicesPage() {
  const qc = useQueryClient();
  const { data: devices = [] } = useQuery({ queryKey: ["devices"], queryFn: api.listDevices });
  const { data: playlists = [] } = useQuery({ queryKey: ["playlists"], queryFn: api.listPlaylists });
  const [name, setName] = useState("");

  const create = useMutation({
    mutationFn: api.createDevice,
    onSuccess: () => {
      setName("");
      qc.invalidateQueries({ queryKey: ["devices"] });
    },
  });
  const assign = useMutation({
    mutationFn: ({ id, playlist_id }: { id: number; playlist_id: number | null }) =>
      api.assignPlaylist(id, playlist_id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["devices"] }),
  });
  const del = useMutation({
    mutationFn: api.deleteDevice,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["devices"] }),
  });

  const ago = (iso: string | null) => {
    if (!iso) return "never";
    const s = (Date.now() - new Date(iso).getTime()) / 1000;
    if (s < 60) return `${Math.floor(s)}s ago`;
    if (s < 3600) return `${Math.floor(s / 60)}m ago`;
    return `${Math.floor(s / 3600)}h ago`;
  };

  return (
    <section>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold">Devices</h2>
        <div className="flex gap-2">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Lobby screen"
            className="border rounded px-2 py-1 text-sm"
          />
          <button
            disabled={!name.trim()}
            onClick={() => create.mutate(name.trim())}
            className="px-3 py-1 bg-slate-900 text-white text-sm rounded disabled:opacity-50"
          >
            Add device
          </button>
        </div>
      </div>

      <div className="bg-white border rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left">
            <tr>
              <th className="p-3">Name</th>
              <th className="p-3">Pairing code</th>
              <th className="p-3">Last seen</th>
              <th className="p-3">Playlist</th>
              <th className="p-3"></th>
            </tr>
          </thead>
          <tbody>
            {devices.length === 0 && (
              <tr>
                <td colSpan={5} className="p-6 text-center text-slate-500">
                  No devices yet.
                </td>
              </tr>
            )}
            {devices.map((d) => (
              <tr key={d.id} className="border-t">
                <td className="p-3 font-medium">
                  {d.name} {d.is_master && <span className="ml-1 text-xs text-slate-500">(master)</span>}
                </td>
                <td className="p-3">
                  {d.pairing_code ? (
                    <code className="bg-amber-100 px-2 py-0.5 rounded">{d.pairing_code}</code>
                  ) : (
                    <span className="text-slate-400">paired</span>
                  )}
                </td>
                <td className="p-3 text-slate-600">{ago(d.last_seen)}</td>
                <td className="p-3">
                  <select
                    value={d.assigned_playlist_id ?? ""}
                    onChange={(e) =>
                      assign.mutate({
                        id: d.id,
                        playlist_id: e.target.value ? Number(e.target.value) : null,
                      })
                    }
                    className="border rounded px-2 py-1"
                  >
                    <option value="">— none —</option>
                    {playlists.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </td>
                <td className="p-3 text-right">
                  <button
                    onClick={() => confirm("Remove device?") && del.mutate(d.id)}
                    className="text-red-600 text-xs hover:underline"
                  >
                    Remove
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
