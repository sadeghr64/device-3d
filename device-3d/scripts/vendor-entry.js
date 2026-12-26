// Optional: regenerate the supplied engine with three@0.187.0 and esbuild@0.28.2.
// From the skill root (dependencies installed):
// npx --no-install esbuild scripts/vendor-entry.js --bundle --minify --format=iife --global-name=D3 --outfile=assets/engine.js
export { Scene, Color, Group, Mesh, MeshPhongMaterial, MeshPhysicalMaterial, BufferGeometry, Float32BufferAttribute,
  BoxGeometry, CylinderGeometry, LatheGeometry, TorusGeometry, SphereGeometry,
  Shape, Path, ExtrudeGeometry, TubeGeometry, CatmullRomCurve3, Vector2, Vector3, Box3,
  WebGLRenderer, PerspectiveCamera, HemisphereLight, DirectionalLight, Raycaster,
  Plane, DoubleSide, CubeTexture, MixOperation } from 'three';
export { OrbitControls } from 'three/addons/controls/OrbitControls.js';
export { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

