export const foodUnits = ["kg", "litres", "packets", "meals", "boxes", "servings"];

const donationStatuses = {
  available: "Available",
  requested: "Requested",
  accepted: "Accepted",
  pickup_scheduled: "Pickup scheduled",
  picked_up: "Picked up",
  delivered: "Delivered",
  expired: "Expired",
  cancelled: "Cancelled",
};

export function donationStatusLabel(status) {
  return donationStatuses[status] || status.replaceAll("_", " ");
}

export function donationStatusClass(status) {
  if (status === "available" || status === "delivered") return "bg-forest-50 text-forest-700";
  if (status === "requested" || status === "pickup_scheduled") return "bg-amber-50 text-amber-700";
  if (status === "cancelled" || status === "expired" || status === "rejected") return "bg-slate-100 text-slate-500";
  return "bg-blue-50 text-blue-700";
}

export function formatDateTime(value) {
  if (!value) return "Not provided";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Not provided" : date.toLocaleString();
}

export function toLocalDateTimeInput(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 16);
}

export function donationImageUrl(imageUrl) {
  if (!imageUrl) return "";
  if (/^https?:\/\//i.test(imageUrl)) return imageUrl;
  const apiUrl = import.meta.env.VITE_API_URL || `${window.location.origin}/api`;
  return `${new URL(apiUrl, window.location.origin).origin}${imageUrl}`;
}