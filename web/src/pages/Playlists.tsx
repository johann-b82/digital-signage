import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api, PlaylistItem } from "../api";

export function PlaylistsPage() {
  const qc = useQueryClient();
  const { data: playlists = [] } = useQuery({ queryKey: ["playlists"], queryFn: api.listPlaylists });
  const { data: media = [] } = useQuery({ queryKey: ["media"], queryFn: api.listMedia });
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [newName, setNewName] = useState("");

  const selected = playlists.find((p) => p.id === selectedId) ?? null;

  useEffect(() => {
    if (!selectedId && playlists.length) setSelectedId(playlists[0].id);
  }, [playlists, selectedId]);

  const create = useMutation({
    mutationFn: (name: string) => api.createPlaylist(name),
    onSuccess: (p) => {
      setNewName("");
      qc.invalidateQueries({ queryKey: ["playlists"] });
      setSelectedId(p.id);
    },
  });

  const save = useMutation({
    mutationFn: (payload: { id: number; items: PlaylistItem[] }) =>
      api.updatePlaylist(payload.id, {
        items: payload.items.map((it) => ({ media_id: it.media_id, duration_s: it.duration_s })),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["playlists"] }),
  });

  const del = useMutation({
    mutationFn: api.deletePlaylist,
    onSuccess: () => {
      setSelectedId(null);
      qc.invalidateQueries({ queryKey: ["playlists"] });
    },
  });

  const [draftItems, setDraftItems] = useState<PlaylistItem[]>([]);
  useEffect(() => {
    setDraftItems(selected ? [...selected.items] : []);
  }, [selected?.id, selected?.updated_at]);

  const move = (idx: number, dir: -1 | 1) => {
    const j = idx + dir;
    if (j < 0 || j >= draftItems.length) return;
    const next = [...draftItems];
    [next[idx], next[j]] = [next[j], next[idx]];
    setDraftItems(next);
  };

  const addItem = (media_id: number) =>
    setDraftItems([
      ...draftItems,
      { id: Date.now(), media_id, position: draftItems.length, duration_s: 10 },
    ]);

  const mediaById = Object.fromEntries(media.map((m) => [m.id, m]));

  return (
    <section className="grid grid-cols-1 md:grid-cols-3 gap-6">
      <aside className="md:col-span-1 bg-white border rounded-lg p-4">
        <h2 className="font-semibold mb-3">Playlists</h2>
        <div className="flex gap-2 mb-3">
          <input
            className="flex-1 border rounded px-2 py-1 text-sm"
            placeholder="New playlist name"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
          />
          <button
            disabled={!newName.trim()}
            onClick={() => create.mutate(newName.trim())}
            className="px-3 py-1 bg-slate-900 text-white text-sm rounded disabled:opacity-50"
          >
            Add
          </button>
        </div>
        <ul className="space-y-1">
          {playlists.map((p) => (
            <li key={p.id}>
              <button
                onClick={() => setSelectedId(p.id)}
                className={`w-full text-left px-3 py-2 rounded text-sm ${
                  p.id === selectedId ? "bg-slate-900 text-white" : "hover:bg-slate-100"
                }`}
              >
                {p.name}
                <span className="ml-2 text-xs opacity-70">({p.items.length})</span>
              </button>
            </li>
          ))}
        </ul>
      </aside>

      <div className="md:col-span-2 bg-white border rounded-lg p-4">
        {!selected ? (
          <p className="text-slate-500">Select or create a playlist.</p>
        ) : (
          <>
            <div className="flex justify-between items-center mb-4">
              <h2 className="font-semibold text-lg">{selected.name}</h2>
              <div className="flex gap-2">
                <button
                  onClick={() => save.mutate({ id: selected.id, items: draftItems })}
                  className="px-3 py-1 bg-slate-900 text-white text-sm rounded"
                >
                  Save
                </button>
                <button
                  onClick={() => confirm("Delete playlist?") && del.mutate(selected.id)}
                  className="px-3 py-1 border text-red-600 text-sm rounded"
                >
                  Delete
                </button>
              </div>
            </div>

            <div className="space-y-2 mb-6">
              {draftItems.length === 0 && (
                <p className="text-slate-500 text-sm">No items. Add media from below.</p>
              )}
              {draftItems.map((it, idx) => {
                const m = mediaById[it.media_id];
                return (
                  <div
                    key={it.id}
                    className="flex items-center gap-3 border rounded p-2 bg-slate-50"
                  >
                    <span className="text-xs text-slate-500 w-6">{idx + 1}.</span>
                    {m?.mime.startsWith("image/") ? (
                      <img src={`/api/media/${m.id}/raw`} className="w-14 h-10 object-cover rounded" />
                    ) : (
                      <div className="w-14 h-10 bg-slate-900 rounded flex items-center justify-center text-white text-xs">
                        MP4
                      </div>
                    )}
                    <span className="flex-1 text-sm truncate">{m?.filename ?? `#${it.media_id}`}</span>
                    <label className="text-xs text-slate-600">
                      duration{" "}
                      <input
                        type="number"
                        min={1}
                        value={it.duration_s}
                        onChange={(e) => {
                          const v = Number(e.target.value) || 1;
                          setDraftItems(
                            draftItems.map((x, i) => (i === idx ? { ...x, duration_s: v } : x)),
                          );
                        }}
                        className="w-16 border rounded px-1 py-0.5 text-sm"
                      />
                      s
                    </label>
                    <button onClick={() => move(idx, -1)} className="px-2 text-slate-600">
                      ↑
                    </button>
                    <button onClick={() => move(idx, 1)} className="px-2 text-slate-600">
                      ↓
                    </button>
                    <button
                      onClick={() => setDraftItems(draftItems.filter((_, i) => i !== idx))}
                      className="px-2 text-red-600"
                    >
                      ✕
                    </button>
                  </div>
                );
              })}
            </div>

            <div>
              <h3 className="text-sm font-semibold mb-2">Add media</h3>
              <div className="grid grid-cols-4 gap-2">
                {media.map((m) => (
                  <button
                    key={m.id}
                    onClick={() => addItem(m.id)}
                    className="border rounded overflow-hidden text-left hover:ring-2 ring-slate-900"
                    title={m.filename}
                  >
                    {m.mime.startsWith("image/") ? (
                      <img src={`/api/media/${m.id}/raw`} className="w-full h-16 object-cover" />
                    ) : (
                      <div className="w-full h-16 bg-slate-900 text-white flex items-center justify-center text-xs">
                        MP4
                      </div>
                    )}
                    <p className="text-xs truncate p-1">{m.filename}</p>
                  </button>
                ))}
              </div>
            </div>
          </>
        )}
      </div>
    </section>
  );
}
