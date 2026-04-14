export type Media = {
  id: number;
  filename: string;
  sha256: string;
  mime: string;
  size: number;
  duration_s: number | null;
  uploaded_at: string;
};

export type PlaylistItem = {
  id: number;
  media_id: number;
  position: number;
  duration_s: number;
};

export type Playlist = {
  id: number;
  name: string;
  updated_at: string;
  items: PlaylistItem[];
};

export type Device = {
  id: number;
  name: string;
  pairing_code: string | null;
  last_seen: string | null;
  assigned_playlist_id: number | null;
  is_master: boolean;
  notes: string;
};

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, {
    ...init,
    headers: {
      ...(init?.body && !(init.body instanceof FormData) ? { "Content-Type": "application/json" } : {}),
      ...(init?.headers ?? {}),
    },
  });
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}: ${await r.text()}`);
  if (r.status === 204) return undefined as T;
  return r.json();
}

export const api = {
  listMedia: () => req<Media[]>("/api/media"),
  uploadMedia: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return req<Media>("/api/media", { method: "POST", body: fd });
  },
  deleteMedia: (id: number) => req<void>(`/api/media/${id}`, { method: "DELETE" }),

  listPlaylists: () => req<Playlist[]>("/api/playlists"),
  createPlaylist: (name: string) =>
    req<Playlist>("/api/playlists", { method: "POST", body: JSON.stringify({ name }) }),
  getPlaylist: (id: number) => req<Playlist>(`/api/playlists/${id}`),
  updatePlaylist: (id: number, body: { name?: string; items?: { media_id: number; duration_s: number }[] }) =>
    req<Playlist>(`/api/playlists/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deletePlaylist: (id: number) => req<void>(`/api/playlists/${id}`, { method: "DELETE" }),

  listDevices: () => req<Device[]>("/api/devices"),
  createDevice: (name: string) =>
    req<Device>("/api/devices", { method: "POST", body: JSON.stringify({ name }) }),
  assignPlaylist: (id: number, playlist_id: number | null) =>
    req<Device>(`/api/devices/${id}/assign`, {
      method: "POST",
      body: JSON.stringify({ playlist_id }),
    }),
  deleteDevice: (id: number) => req<void>(`/api/devices/${id}`, { method: "DELETE" }),
};
