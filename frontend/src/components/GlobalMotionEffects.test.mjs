import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const css = readFileSync(fileURLToPath(new URL("../styles/motion-system.css", import.meta.url)), "utf8");
const source = readFileSync(fileURLToPath(new URL("./GlobalMotionEffects.jsx", import.meta.url)), "utf8");
const appSource = readFileSync(fileURLToPath(new URL("../App.jsx", import.meta.url)), "utf8");
const mainSource = readFileSync(fileURLToPath(new URL("../main.jsx", import.meta.url)), "utf8");

test("motion system wires reduced-motion safeguards and global form feedback", () => {
  assert.match(css, /@media\s*\(prefers-reduced-motion:\s*reduce\)/);
  assert.match(css, /@keyframes\s+bp-fade-up/);
  assert.match(css, /@keyframes\s+bp-shake-x/);
  assert.match(css, /@keyframes\s+bp-field-typing/);
  assert.match(css, /\.bp-auth-progress-fill/);
  assert.match(css, /\[data-bp-typing="true"\]/);
  assert.match(css, /\[data-bp-shake="true"\]/);
  assert.match(mainSource, /import\s+"\.\/styles\/motion-system\.css";/);
  assert.match(appSource, /<MotionConfig\s+reducedMotion="user">/);
  assert.match(appSource, /<GlobalMotionEffects\s*\/>/);
  assert.match(source, /\(prefers-reduced-motion:\s*reduce\)/);
  assert.match(source, /data-bp-typing/);
  assert.match(source, /data-bp-shake/);
  assert.match(source, /data-bp-tilting/);
  assert.match(css, /perspective\(920px\)\s*rotateX/);
});
