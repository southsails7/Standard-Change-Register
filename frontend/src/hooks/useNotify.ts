import { useLocation, useNavigate } from "react-router";

import type { NoticeState } from "../components/NavigationNotice";

interface NotifyOptions {
  to?: string;
  push?: boolean;
  severity?: NoticeState["severity"];
}

export function useNotify() {
  const navigate = useNavigate();
  const location = useLocation();
  return (notice: string, { to, push = false, severity }: NotifyOptions = {}) => {
    const state: NoticeState = { notice, severity };
    navigate(to ?? `${location.pathname}${location.search}`, { replace: !push, state });
  };
}
