import { useState } from "react";

const PLACEHOLDER_SRC = `${import.meta.env.BASE_URL}placeholder-frame.svg`;

interface ImageWithFallbackProps {
  src: string;
  alt: string;
  className?: string;
  loading?: "lazy" | "eager";
  style?: React.CSSProperties;
}

/**
 * Declarative image component with fallback to placeholder on load error.
 * Remounting via key prop at parent is used to reset error state.
 */
export default function ImageWithFallback({
  src,
  alt,
  className,
  loading,
  style,
}: ImageWithFallbackProps) {
  const [hasError, setHasError] = useState(false);

  return (
    <img
      src={hasError ? PLACEHOLDER_SRC : src}
      alt={alt}
      className={className}
      loading={loading}
      style={style}
      onError={() => {
        setHasError(true);
      }}
    />
  );
}
