import { Component, Suspense, lazy, useEffect, useState } from "react";
import ServiceIllustration from "../ServiceIllustration";

const PropertyStage3DCanvas = lazy(() => import("./PropertyStage3DCanvas.jsx"));

function detectWebGLSupport() {
  if (typeof window === "undefined" || typeof document === "undefined") return false;
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl2") || canvas.getContext("webgl") || canvas.getContext("experimental-webgl")),
    );
  } catch {
    return false;
  }
}

function matchesMedia(query) {
  if (!query) return true;
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") return false;
  return window.matchMedia(query).matches;
}

class SceneErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { failed: false };
  }

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (this.state.failed) return this.props.fallback;
    return this.props.children;
  }
}

export default function PropertyStage3D({
  variant = "login",
  formProgress = 0,
  submitting = false,
  hasError = false,
  service = "painting",
  mediaQuery = "",
  className = "",
  fallbackClassName = "",
}) {
  const [webGLSupported] = useState(detectWebGLSupport);
  const [mediaActive, setMediaActive] = useState(() => matchesMedia(mediaQuery));

  useEffect(() => {
    if (!mediaQuery || typeof window === "undefined" || typeof window.matchMedia !== "function") {
      setMediaActive(true);
      return undefined;
    }
    const mql = window.matchMedia(mediaQuery);
    const update = () => setMediaActive(mql.matches);
    update();
    mql.addEventListener("change", update);
    return () => mql.removeEventListener("change", update);
  }, [mediaQuery]);

  if (!mediaActive) return null;

  const fallback = (
    <div className={`bp-stage-3d-fallback ${fallbackClassName}`.trim()} aria-hidden="true">
      <ServiceIllustration service={service} className="auth-service-art" width={140} height={140} />
    </div>
  );

  if (!webGLSupported) {
    return fallback;
  }

  return (
    <div className={`bp-stage-3d bp-stage-3d-${variant} ${className}`.trim()} aria-hidden="true">
      <SceneErrorBoundary fallback={fallback}>
        <Suspense fallback={fallback}>
          <PropertyStage3DCanvas
            variant={variant}
            formProgress={formProgress}
            submitting={submitting}
            hasError={hasError}
          />
        </Suspense>
      </SceneErrorBoundary>
    </div>
  );
}
