import { http } from "../api/httpClient";

export const userService = {
  list: (role) => http.get("/users", { role }),
  create: (payload) => http.post("/users", payload),
  update: (id, payload) => http.patch(`/users/${id}`, payload),
  remove: (id) => http.delete(`/users/${id}`),
  instructors: () => http.get("/instructors"),

  uploadAvatar: (file) => {
    const form = new FormData();

    form.append("file", file);

    return http.upload("/users/me/avatar", form);
  },

  removeAvatar: () => http.delete("/users/me/avatar")
};
