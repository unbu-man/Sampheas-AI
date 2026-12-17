import { CircleAlert } from "lucide-react";

export async function request(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(typeof payload.detail === "string" ? payload.detail : "Could not complete the request. Please try again.");
  }
  return response.json();
}

export function Notice({ children }) {
  return <p className="notice" role="alert"><CircleAlert size={18} aria-hidden="true" />{children}</p>;
}
