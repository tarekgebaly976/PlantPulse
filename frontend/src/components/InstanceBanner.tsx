"use client";

import { Badge } from "@mantine/core";
import { useEffect, useState } from "react";

/** A label starting with DEMO marks the public demo (blue); any other label a test copy (red). */
const isDemo = (label: string) => label.trim().toUpperCase().startsWith("DEMO");

/** In a test copy: the red TEST icon in the browser tab / iPhone home screen, and "TEST · " in front of the tab title.
 *  In the demo: the blue DEMO icon and "DEMO · ". The real system keeps the normal (dark blue) icon. */
function markTestCopy(demo: boolean): () => void {
  const prefix = demo ? "DEMO · " : "TEST · ";
  const dir = demo ? "/icons/demo/" : "/icons/test/";
  const apply = () => {
    for (const link of document.querySelectorAll<HTMLLinkElement>('link[rel~="icon"], link[rel="apple-touch-icon"]')) {
      const path = new URL(link.href).pathname;
      if (path.startsWith("/icons/") && !path.startsWith(dir)) link.href = path.replace(/^\/icons\/(test\/|demo\/)?/, dir);
    }
    if (!document.title.startsWith(prefix)) document.title = prefix + document.title;
  };
  apply();
  // The app re-renders the head on navigation; put the TEST icon and title back each time.
  const obs = new MutationObserver(apply);
  obs.observe(document.head, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["href"] });
  return () => obs.disconnect();
}

/** Label on every page of a test installation (red) or the public demo (blue), from CMMS_INSTANCE_LABEL on the server;
 *  nothing on a real one. Pages without the app frame (sign-in) show it large at the bottom; inside the app frame it sits
 *  in the header (`inline`, first word only), so it never covers the menu's user card or the phone's bottom bar. */
export function InstanceBanner({ inline = false }: { inline?: boolean }) {
  const [label, setLabel] = useState("");
  useEffect(() => {
    fetch("/api/v1/meta").then((r) => (r.ok ? r.json() : null)).then((m: { instance_label?: string } | null) => {
      setLabel(m?.instance_label ?? "");
    }).catch(() => undefined);
  }, []);
  useEffect(() => (label && !inline ? markTestCopy(isDemo(label)) : undefined), [label, inline]);
  if (!label) return null;
  const color = isDemo(label) ? "blue" : "red";
  if (inline) {
    return (
      <Badge color={color} size="md" radius="sm" variant="filled" title={label} data-testid="instance-badge" style={{ flexShrink: 0 }}>
        {label.split(/\s+[–-]\s+/)[0]}
      </Badge>
    );
  }
  return (
    <Badge color={color} size="xl" radius="sm" variant="filled" data-testid="instance-banner" className="pp-instance-fixed"
      style={{ position: "fixed", bottom: 12, left: "50%", transform: "translateX(-50%)", zIndex: 1000, pointerEvents: "none", boxShadow: "0 2px 8px rgba(0,0,0,.3)" }}>
      {label}
    </Badge>
  );
}
