import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef } from "react";
import { api } from "../api";

export function MediaPage() {
  const qc = useQueryClient();
  const fileInput = useRef<HTMLInputElement>(null);
  const { data: media = [], isLoading } = useQuery({
    queryKey: ["media"],
    queryFn: api.listMedia,
  });

  const upload = useMutation({
    mutationFn: async (files: FileList) => {
      for (const f of Array.from(files)) {
        await api.uploadMedia(f);
      }
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["media"] }),
  });

  const del = useMutation({
    mutationFn: api.deleteMedia,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["media"] }),
  });

  return (
    <section>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold">Media Library</h2>
        <div>
          <input
            ref={fileInput}
            type="file"
            multiple
            accept="image/jpeg,image/png,image/webp,video/mp4"
            className="hidden"
            onChange={(e) => e.target.files && upload.mutate(e.target.files)}
          />
          <button
            onClick={() => fileInput.current?.click()}
            className="px-4 py-2 bg-slate-900 text-white rounded-md text-sm hover:bg-slate-700"
            disabled={upload.isPending}
          >
            {upload.isPending ? "Uploading…" : "Upload"}
          </button>
        </div>
      </div>

      {isLoading ? (
        <p className="text-slate-500">Loading…</p>
      ) : media.length === 0 ? (
        <p className="text-slate-500">No media yet. Upload images (JPEG/PNG/WebP) or MP4 videos.</p>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
          {media.map((m) => (
            <div key={m.id} className="bg-white rounded-lg shadow-sm overflow-hidden border">
              {m.mime.startsWith("image/") ? (
                <img
                  src={`/api/media/${m.id}/raw`}
                  alt={m.filename}
                  className="w-full h-40 object-cover bg-slate-100"
                />
              ) : (
                <video
                  src={`/api/media/${m.id}/raw`}
                  className="w-full h-40 object-cover bg-slate-900"
                  muted
                />
              )}
              <div className="p-3">
                <p className="text-sm truncate font-medium" title={m.filename}>
                  {m.filename}
                </p>
                <p className="text-xs text-slate-500">
                  {(m.size / 1024 / 1024).toFixed(2)} MB · {m.mime}
                </p>
                <button
                  onClick={() => del.mutate(m.id)}
                  className="mt-2 text-xs text-red-600 hover:underline"
                >
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
