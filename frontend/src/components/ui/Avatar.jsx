import { useEffect, useState } from "react";

import { mediaUrl } from "../../config/env";
import { cx } from "../../utils/format";

const SIZES = {
  sm: "h-9 w-9 text-xs",
  md: "h-12 w-12 text-sm",
  lg: "h-28 w-28 text-3xl"
};

function initials(name = "") {
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");
}

/** The user's picture, or their initials on a gradient when they have none. */
export default function Avatar({ user, size = "md", className = "" }) {
  const src = mediaUrl(user?.avatar_url);
  const [failed, setFailed] = useState(false);

  useEffect(() => setFailed(false), [src]);

  if (src && !failed) {
    return (
      <img
        src={src}
        alt=""
        referrerPolicy="no-referrer"
        onError={() => setFailed(true)}
        className={cx("shrink-0 rounded-full object-cover shadow-sm ring-2 ring-white", SIZES[size], className)}
      />
    );
  }

  return (
    <span
      className={cx(
        "flex shrink-0 items-center justify-center rounded-full bg-linear-to-br from-violet-500 to-fuchsia-500 font-bold text-white shadow-sm ring-2 ring-white",
        SIZES[size],
        className
      )}
    >
      {initials(user?.name)}
    </span>
  );
}
