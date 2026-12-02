import { useState } from "react";

import { cx } from "../../utils/format";

/**
 * Shows the picture at `src`. If the file does not exist (or fails to load),
 * shows `children` instead: the built-in illustration.
 */
export default function CoverImage({ src, alt = "", className = "", children }) {
  const [failed, setFailed] = useState(false);

  if (!src || failed) {
    return <div className={className}>{children}</div>;
  }

  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      onError={() => setFailed(true)}
      className={cx("object-cover", className)}
    />
  );
}
