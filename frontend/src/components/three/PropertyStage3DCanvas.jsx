import { useEffect, useRef } from "react";
import * as THREE from "three";

const SWATCH_COLORS = [
  0xf59e0b, // Warm amber paint
  0x2563eb, // Coastal plumbing blue
  0x10b981, // Verified emerald
  0x7c3aed, // Accent violet
  0xea580c, // Terracotta orange
  0x38bdf8, // Sky waterproofing
];

const WAVE_VERTEX_SHADER = `
  varying vec2 vUv;
  uniform float uTime;
  void main() {
    vUv = uv;
    vec3 pos = position;
    pos.z += sin(pos.x * 2.4 + uTime * 0.9) * 0.14;
    pos.z += cos(pos.y * 2.1 + uTime * 0.7) * 0.12;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
  }
`;

const WAVE_FRAGMENT_SHADER = `
  varying vec2 vUv;
  uniform float uTime;
  uniform vec3 uColorA;
  uniform vec3 uColorB;
  uniform float uIntensity;
  void main() {
    float wave = 0.5 + 0.5 * sin(uTime * 0.8 + vUv.x * 5.0 + vUv.y * 3.0);
    vec3 col = mix(uColorA, uColorB, wave);
    float vignette = smoothstep(0.95, 0.25, distance(vUv, vec2(0.5)));
    gl_FragColor = vec4(col, (0.14 + 0.14 * wave) * vignette * uIntensity);
  }
`;

export default function PropertyStage3DCanvas({
  variant = "login",
  formProgress = 0,
  submitting = false,
  hasError = false,
  className = "",
}) {
  const hostRef = useRef(null);
  const stateRef = useRef({ formProgress, submitting, hasError });
  stateRef.current = { formProgress, submitting, hasError };

  useEffect(() => {
    const container = hostRef.current;
    if (!container) return undefined;

    const width = Math.max(container.clientWidth || 320, 120);
    const height = Math.max(container.clientHeight || 220, 120);
    const isMobile = /iPhone|iPad|Android/i.test(navigator.userAgent) || window.innerWidth < 768;
    const motionQuery = window.matchMedia?.("(prefers-reduced-motion: reduce)");

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({
        antialias: !isMobile,
        alpha: true,
        powerPreference: "high-performance",
      });
    } catch {
      return undefined;
    }

    renderer.setPixelRatio(isMobile ? 1 : Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height, false);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    renderer.domElement.style.display = "block";
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(variant === "login" ? 38 : 35, width / height, 0.1, 60);
    camera.position.set(0, variant === "login" ? 1.05 : 0.8, variant === "login" ? 7.2 : 6.4);

    // Lightweight 2-light setup (no heavy real-time shadow maps for 60fps mobile performance)
    const ambient = new THREE.AmbientLight(0xdbeafe, 1.35);
    const keyLight = new THREE.DirectionalLight(0xfff7ed, 2.2);
    keyLight.position.set(4.5, 6.5, 5.5);
    const rimLight = new THREE.DirectionalLight(variant === "login" ? 0x60a5fa : 0xf59e0b, 1.25);
    rimLight.position.set(-5, -1, 4);
    scene.add(ambient, keyLight, rimLight);

    // Custom liquid paint wave GLSL shader plane
    const waveGeo = new THREE.PlaneGeometry(11, 7, 24, 16);
    const waveMat = new THREE.ShaderMaterial({
      vertexShader: WAVE_VERTEX_SHADER,
      fragmentShader: WAVE_FRAGMENT_SHADER,
      transparent: true,
      depthWrite: false,
      uniforms: {
        uTime: { value: 0 },
        uColorA: { value: new THREE.Color(variant === "login" ? "#2563eb" : "#ea580c") },
        uColorB: { value: new THREE.Color(variant === "login" ? "#f59e0b" : "#38bdf8") },
        uIntensity: { value: variant === "login" ? 1.0 : 0.72 },
      },
    });
    const waveMesh = new THREE.Mesh(waveGeo, waveMat);
    waveMesh.position.set(0, 0, -2.5);
    scene.add(waveMesh);

    // Root architectural group
    const root = new THREE.Group();
    scene.add(root);

    const wallMat = new THREE.MeshStandardMaterial({
      color: variant === "login" ? 0xe2e8f0 : 0xf8fafc,
      roughness: 0.35,
      metalness: 0.12,
    });
    const accentWingMat = new THREE.MeshStandardMaterial({
      color: variant === "login" ? 0x3b82f6 : 0xea580c,
      roughness: 0.28,
      metalness: 0.22,
    });
    const roofMat = new THREE.MeshStandardMaterial({
      color: 0xf59e0b,
      roughness: 0.3,
      metalness: 0.25,
      emissive: 0x78350f,
      emissiveIntensity: 0.18,
    });
    const baseMat = new THREE.MeshStandardMaterial({
      color: 0x1e293b,
      roughness: 0.55,
      metalness: 0.35,
    });

    const baseGeo = new THREE.BoxGeometry(3.2, 0.26, 2.5);
    const baseMesh = new THREE.Mesh(baseGeo, baseMat);
    baseMesh.position.y = -1.1;

    const mainTowerGeo = new THREE.BoxGeometry(1.75, 1.9, 1.45);
    const mainTower = new THREE.Mesh(mainTowerGeo, wallMat);
    mainTower.position.set(-0.28, -0.02, 0);

    const sideWingGeo = new THREE.BoxGeometry(1.05, 1.25, 1.15);
    const sideWing = new THREE.Mesh(sideWingGeo, accentWingMat);
    sideWing.position.set(0.92, -0.34, 0.12);

    const roofGeo = new THREE.ConeGeometry(1.42, 0.88, 4);
    const roof = new THREE.Mesh(roofGeo, roofMat);
    roof.rotation.y = Math.PI / 4;
    roof.position.set(-0.28, 1.36, 0);

    const wingCapGeo = new THREE.BoxGeometry(1.16, 0.14, 1.26);
    const wingCap = new THREE.Mesh(wingCapGeo, baseMat);
    wingCap.position.set(0.92, 0.33, 0.12);

    root.add(baseMesh, mainTower, sideWing, roof, wingCap);

    // Interactive glowing windows triggered progressively as user fills the form
    const windowGeo = new THREE.BoxGeometry(0.32, 0.26, 0.08);
    const windowMaterials = [];
    const windowOffsets = [
      [-0.64, 0.42, 0.74],
      [0.08, 0.42, 0.74],
      [-0.64, -0.1, 0.74],
      [0.08, -0.1, 0.74],
      [0.92, -0.05, 0.71],
      [0.92, -0.45, 0.71],
    ];
    windowOffsets.forEach(([x, y, z]) => {
      const mat = new THREE.MeshStandardMaterial({
        color: 0x0f172a,
        emissive: 0xfbbf24,
        emissiveIntensity: 0.15,
        roughness: 0.2,
      });
      windowMaterials.push(mat);
      const win = new THREE.Mesh(windowGeo, mat);
      win.position.set(x, y, z);
      root.add(win);
    });

    // Instanced orbiting paint & material swatch tiles (single draw call)
    const swatchCount = variant === "login" ? 12 : 8;
    const swatchGeo = new THREE.BoxGeometry(0.28, 0.38, 0.05);
    const swatchMat = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.24,
      metalness: 0.18,
    });
    const swatches = new THREE.InstancedMesh(swatchGeo, swatchMat, swatchCount);
    const tmpColor = new THREE.Color();
    const dummy = new THREE.Object3D();
    for (let i = 0; i < swatchCount; i += 1) {
      tmpColor.setHex(SWATCH_COLORS[i % SWATCH_COLORS.length]);
      swatches.setColorAt(i, tmpColor);
    }
    if (swatches.instanceColor) swatches.instanceColor.needsUpdate = true;
    scene.add(swatches);

    // Subtle wire orbit ring framing the architectural volume
    const ringGeo = new THREE.TorusGeometry(2.35, 0.015, 8, 72);
    const ringMat = new THREE.MeshBasicMaterial({
      color: variant === "login" ? 0x93c5fd : 0xfdba74,
      transparent: true,
      opacity: 0.35,
    });
    const orbitRing = new THREE.Mesh(ringGeo, ringMat);
    orbitRing.rotation.x = Math.PI * 0.42;
    orbitRing.rotation.y = 0.22;
    scene.add(orbitRing);

    const pointer = { targetX: 0, targetY: 0, x: 0, y: 0 };
    const pointerTarget = container.closest("section") || container;
    const onPointerMove = (event) => {
      const rect = pointerTarget.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      pointer.targetX = ((event.clientX - rect.left) / rect.width - 0.5) * 2;
      pointer.targetY = ((event.clientY - rect.top) / rect.height - 0.5) * 2;
    };
    const onPointerLeave = () => {
      pointer.targetX = 0;
      pointer.targetY = 0;
    };
    pointerTarget.addEventListener("pointermove", onPointerMove, { passive: true });
    pointerTarget.addEventListener("pointerleave", onPointerLeave, { passive: true });

    let frameId = 0;
    let disposed = false;
    let elapsed = 0;
    let lastTime = performance.now();
    let errorFlash = 0;
    let prevError = stateRef.current.hasError;

    const renderFrame = (now) => {
      if (disposed) return;
      const dt = Math.min((now - lastTime) / 1000, 0.05);
      lastTime = now;

      const { formProgress: progress, submitting: isBusy, hasError: err } = stateRef.current;
      if (err && !prevError) errorFlash = 1.0;
      prevError = err;
      errorFlash = Math.max(0, errorFlash - dt * 1.8);

      const speedBoost = isBusy ? 2.8 : 1 + (progress / 100) * 0.45;
      elapsed += dt * speedBoost;
      waveMat.uniforms.uTime.value = elapsed;

      pointer.x += (pointer.targetX - pointer.x) * 0.08;
      pointer.y += (pointer.targetY - pointer.y) * 0.08;

      const progressRatio = Math.max(0, Math.min(1, progress / 100));
      root.rotation.y = -0.45 + elapsed * 0.28 + pointer.x * 0.38 + progressRatio * 0.42;
      root.rotation.x = 0.14 + pointer.y * 0.16;
      root.position.y = Math.sin(elapsed * 1.3) * 0.08 + (isBusy ? 0.14 : 0);

      roof.position.y = 1.36 + (isBusy ? 0.16 + Math.sin(elapsed * 5) * 0.04 : progressRatio * 0.06);
      roofMat.emissive.setHex(errorFlash > 0.05 ? 0xdc2626 : isBusy ? 0x059669 : 0x78350f);
      roofMat.emissiveIntensity = 0.18 + progressRatio * 0.45 + errorFlash * 0.65;

      // Light up building windows proportionally to form completion
      windowMaterials.forEach((mat, index) => {
        const threshold = (index + 1) / windowMaterials.length;
        const lit = progressRatio >= threshold - 0.12 || isBusy;
        mat.emissive.setHex(errorFlash > 0.1 ? 0xef4444 : isBusy ? 0x34d399 : 0xfbbf24);
        const targetIntensity = errorFlash > 0.1 ? 1.1 : lit ? 1.15 : 0.16;
        mat.emissiveIntensity += (targetIntensity - mat.emissiveIntensity) * 0.12;
      });

      // Orbit instanced paint swatches
      for (let i = 0; i < swatchCount; i += 1) {
        const angle = (i / swatchCount) * Math.PI * 2 + elapsed * 0.42;
        const radius = (variant === "login" ? 2.45 : 2.15) + Math.sin(elapsed * 1.4 + i) * 0.09;
        dummy.position.set(
          Math.cos(angle) * radius,
          Math.sin(angle * 2 + i) * 0.45,
          Math.sin(angle) * radius * 0.72,
        );
        dummy.rotation.set(elapsed * 0.4 + i, angle + elapsed * 0.5, 0.2);
        const scale = 0.85 + Math.sin(elapsed * 1.8 + i) * 0.12;
        dummy.scale.setScalar(scale);
        dummy.updateMatrix();
        swatches.setMatrixAt(i, dummy.matrix);
      }
      swatches.instanceMatrix.needsUpdate = true;
      orbitRing.rotation.z = elapsed * 0.18;

      renderer.render(scene, camera);

      if (!motionQuery?.matches && document.visibilityState === "visible") {
        frameId = window.requestAnimationFrame(renderFrame);
      }
    };

    const startOrStopLoop = () => {
      window.cancelAnimationFrame(frameId);
      if (motionQuery?.matches) {
        renderFrame(performance.now());
        return;
      }
      if (document.visibilityState === "visible") {
        lastTime = performance.now();
        frameId = window.requestAnimationFrame(renderFrame);
      }
    };

    const resizeObserver = typeof ResizeObserver !== "undefined"
      ? new ResizeObserver((entries) => {
          const entry = entries[0]?.contentRect;
          if (!entry || entry.width < 10 || entry.height < 10) return;
          camera.aspect = entry.width / entry.height;
          camera.updateProjectionMatrix();
          renderer.setSize(entry.width, entry.height, false);
        })
      : null;
    resizeObserver?.observe(container);

    document.addEventListener("visibilitychange", startOrStopLoop);
    motionQuery?.addEventListener("change", startOrStopLoop);
    startOrStopLoop();

    return () => {
      disposed = true;
      window.cancelAnimationFrame(frameId);
      resizeObserver?.disconnect();
      document.removeEventListener("visibilitychange", startOrStopLoop);
      motionQuery?.removeEventListener("change", startOrStopLoop);
      pointerTarget.removeEventListener("pointermove", onPointerMove);
      pointerTarget.removeEventListener("pointerleave", onPointerLeave);
      scene.traverse((obj) => {
        obj.geometry?.dispose?.();
        if (Array.isArray(obj.material)) obj.material.forEach((m) => m?.dispose?.());
        else obj.material?.dispose?.();
      });
      renderer.dispose();
      container.innerHTML = "";
    };
  }, [variant]);

  return (
    <div
      ref={hostRef}
      aria-hidden="true"
      className={`bp-stage-3d-canvas ${className}`.trim()}
    />
  );
}
