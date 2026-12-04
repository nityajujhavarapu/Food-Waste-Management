import { useEffect, useState } from "react";
import api from "../services/api";
import { getErrorMessage } from "../services/api";

export function useDashboard() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api.get("/dashboard/stats")
      .then(({ data }) => { if (active) setStats(data); })
      .catch((reason) => { if (active) setError(getErrorMessage(reason)); });
    return () => { active = false; };
  }, []);

  return { stats, error };
}
