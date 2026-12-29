// 3D view of the parts returned by gearbox.webapi.preview().
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const decode = (b64, Type) => new Type(Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)).buffer);

export class Viewer {
  constructor(host) {
    this.host = host;
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.localClippingEnabled = true;
    host.append(this.renderer.domElement);
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(32, 1, 1, 5000);
    this.camera.up.set(0, 0, 1);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.addEventListener("change", () => this.draw());
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x8890a0, 1.9));
    for (const [x, y, z, k] of [[1, -2, 3, 1.7], [-2, 1, 1, 0.7]]) {
      const l = new THREE.DirectionalLight(0xffffff, k);
      l.position.set(x, y, z);
      this.scene.add(l);
    }
    this.root = new THREE.Group();
    this.scene.add(this.root);
    this.plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
    this.explode = 0;
    this.cut = false;
    this.hidden = new Set();
    this.focus = null;
    new ResizeObserver(() => this.resize()).observe(host);
    this.resize();
  }

  setParts(parts) {
    const first = !this.root.children.length;
    this.root.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
    this.root.clear();
    for (const p of parts) {
      const indexed = new THREE.BufferGeometry();
      indexed.setAttribute("position", new THREE.BufferAttribute(decode(p.v, Float32Array), 3));
      indexed.setIndex(new THREE.BufferAttribute(decode(p.t, Uint32Array), 1));
      const geometry = indexed.toNonIndexed();       // flat shading keeps CAD edges crisp
      geometry.computeVertexNormals();
      const material = new THREE.MeshStandardMaterial({ color: p.color, roughness: 0.6, metalness: 0.05, side: THREE.DoubleSide });
      const group = new THREE.Group();
      group.userData = { id: p.id, explode: p.explode, material };
      for (const m of p.places) {
        const mesh = new THREE.Mesh(geometry, material);
        mesh.matrixAutoUpdate = false;
        mesh.matrix.set(...m, 0, 0, 0, 1);
        group.add(mesh);
      }
      this.root.add(group);
    }
    this.update();
    if (first) this.frame();
  }

  update() {
    for (const g of this.root.children) {
      const { id, explode, material } = g.userData;
      g.position.z = explode * this.explode;
      g.visible = this.focus ? this.focus === id : !this.hidden.has(id);
      material.clippingPlanes = this.cut ? [this.plane] : [];
      material.needsUpdate = true;
    }
    this.draw();
  }

  frame() {
    const box = new THREE.Box3();
    this.root.updateMatrixWorld(true);
    for (const g of this.root.children) if (g.visible) box.expandByObject(g);
    if (box.isEmpty()) return;
    const ball = box.getBoundingSphere(new THREE.Sphere());
    const angle = Math.min(this.camera.fov, this.camera.fov * this.camera.aspect) * Math.PI / 360;
    const dir = new THREE.Vector3(0.62, -1, 0.62).normalize();
    this.controls.target.copy(ball.center);
    this.camera.position.copy(ball.center).addScaledVector(dir, (ball.radius / Math.sin(angle)) * 1.02);
    this.controls.update();
    this.draw();
  }

  resize() {
    const { clientWidth: w, clientHeight: h } = this.host;
    if (!w || !h) return;
    this.renderer.setSize(w, h);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.draw();
  }

  draw() {
    this.renderer.render(this.scene, this.camera);
  }
}
