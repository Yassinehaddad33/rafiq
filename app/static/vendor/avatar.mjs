// 3D Rafik for the talk screen: Microsoft Rocketbox Male_Adult_07 (MIT, see rafik/LICENSE).
import * as THREE from "three";
import { FBXLoader } from "three/addons/loaders/FBXLoader.js";

const DIR = "/static/vendor/rafik/";
const BLANK = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=";

export async function mount(stage, view) {
  const manager = new THREE.LoadingManager();
  // The FBX points at Windows .tga paths: serve the shrunk .png colour maps, skip normal/specular maps.
  manager.setURLModifier(u => {
    if (!/\.tga$/i.test(u)) return u;
    const name = u.split(/[\\/]/).pop();
    return /_color\.tga$/i.test(name) ? DIR + name.replace(/\.tga$/i, ".png") : BLANK;
  });
  manager.addHandler(/\.tga$/i, new THREE.TextureLoader(manager));
  const model = await new FBXLoader(manager).loadAsync(DIR + "rafik.fbx");

  const morphs = [];
  model.traverse(o => {
    if (!o.isMesh) return;
    for (const m of [o.material].flat()) { m.normalMap = null; m.specularMap = null; m.shininess = 4; m.needsUpdate = true; }
    const d = o.morphTargetDictionary;
    if (!d) return;
    const idx = key => d[Object.keys(d).find(n => n.endsWith(key))];
    morphs.push({ inf: o.morphTargetInfluences, jaw: idx("AK_25_JawOpen"), blink: idx("AU_45_Blink") });
  });

  const scene = new THREE.Scene();
  const sun = new THREE.DirectionalLight(0xfff4e6, 2.2);
  sun.position.set(80, 200, 300);
  scene.add(model, new THREE.HemisphereLight(0xffffff, 0x9a8a76, 2.4), sun);
  model.updateMatrixWorld(true);
  let headBone;
  model.traverse(o => { if (/Bip01.Head$/.test(o.name)) headBone = o; });
  const head = headBone.getWorldPosition(new THREE.Vector3());
  const camera = new THREE.PerspectiveCamera(18, 1, 1, 5000);
  // "Bip01 Head" sits at the skull base: aim a little above it so the eyes land in the upper third of the stage
  camera.position.set(head.x, head.y + 10, head.z + 125);
  camera.lookAt(head.x, head.y + 4, head.z);

  const canvas = document.createElement("canvas");
  canvas.className = "rafik-3d-avatar";
  canvas.setAttribute("aria-hidden", "true");
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(2, devicePixelRatio || 1));
  stage.prepend(canvas);
  stage.classList.add("has-3d");

  let jaw = 0, lastBlink = 0, nextBlink = 2;
  renderer.setAnimationLoop(ms => {
    if (!view.classList.contains("active")) return;
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (w !== renderer.domElement.width / renderer.getPixelRatio() || h !== renderer.domElement.height / renderer.getPixelRatio()) {
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }
    const s = ms / 1000;
    // shortcut: mouth follows the "speaking" state, not the audio; drive it from the audio level for real lip-sync
    const target = stage.classList.contains("speaking") ? 0.1 + 0.35 * Math.abs(Math.sin(s * 11) * Math.sin(s * 4.3)) : 0;
    jaw += (target - jaw) * 0.35;
    if (s > nextBlink) { lastBlink = s; nextBlink = s + 2.5 + Math.random() * 3; }
    const blink = s - lastBlink < 0.12 ? 1 : 0;
    for (const m of morphs) {
      if (m.jaw !== undefined) m.inf[m.jaw] = jaw;
      if (m.blink !== undefined) m.inf[m.blink] = blink;
    }
    model.rotation.y = 0.04 * Math.sin(s * 0.5);
    renderer.render(scene, camera);
  });
}
