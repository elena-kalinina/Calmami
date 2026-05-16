import React from "react";

declare global {
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace JSX {
    interface IntrinsicElements {
      "model-viewer": React.DetailedHTMLProps<
        React.HTMLAttributes<HTMLElement> & {
          src?: string;
          alt?: string;
          "auto-rotate"?: boolean | string;
          "camera-controls"?: boolean | string;
          "shadow-intensity"?: string | number;
          "rotation-per-second"?: string;
          exposure?: string | number;
          "environment-image"?: string;
          ar?: boolean | string;
          loading?: "auto" | "lazy" | "eager";
        },
        HTMLElement
      >;
    }
  }
}

type Tone = "ocean" | "terracotta" | "sage";

interface Props {
  src: string | null;
  fallbackImage?: string | null;
  title?: string;
  height?: number;
  tone?: Tone;
}

const BACKDROPS: Record<Tone, string> = {
  ocean: "linear-gradient(150deg, #F4F8FA 0%, #E6F0F3 100%)",
  terracotta: "linear-gradient(150deg, #FFF8F4 0%, #F3ECE2 100%)",
  sage: "linear-gradient(150deg, #F6FAF6 0%, #ECF3EE 100%)",
};

const SHADOW_TINT: Record<Tone, string> = {
  ocean: "rgba(94, 142, 159, 0.10)",
  terracotta: "rgba(196, 115, 91, 0.10)",
  sage: "rgba(122, 158, 134, 0.12)",
};

export function ModelViewer({ src, fallbackImage, title, height = 300, tone = "terracotta" }: Props) {
  return (
    <div
      className="breathe"
      style={{
        background: BACKDROPS[tone],
        borderRadius: 28,
        height,
        overflow: "hidden",
        boxShadow: `0 12px 48px ${SHADOW_TINT[tone]}, 0 2px 8px ${SHADOW_TINT[tone]}`,
        position: "relative",
      }}
    >
      {src ? (
        <model-viewer
          src={src}
          alt={title || "3D anatomy model"}
          auto-rotate
          camera-controls
          shadow-intensity="0.6"
          rotation-per-second="20deg"
          exposure="1"
          style={{ width: "100%", height: "100%", background: "transparent" }}
        />
      ) : fallbackImage ? (
        <img
          src={fallbackImage}
          alt={title || "anatomy reference"}
          style={{ width: "100%", height: "100%", objectFit: "contain" }}
        />
      ) : (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            height: "100%",
            color: "var(--muted)",
            fontStyle: "italic",
            fontSize: 14,
          }}
        >
          Preparing visualization...
        </div>
      )}
    </div>
  );
}
