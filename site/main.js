/* ============================================================
   La Scapula en 3D — visualiseur anatomique
   ============================================================ */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

/* ---------------------------------------------------------- contenus */
const STRUCTURES = {
  /* ---- l'os ---- */
  epine: {
    nom: 'Épine de la scapula', court: 'Épine', type: 'os', cat: 'Os',
    resume: 'La grande crête qui traverse le dos de l’omoplate.',
    detail: 'C’est la « montagne » du dos de l’omoplate ! Elle sépare la fosse supra-épineuse (au-dessus) de la fosse infra-épineuse (en dessous). Sous la peau, on la sent très bien : c’est l’arête dure au milieu du haut du dos.',
    fait: 'Le trapèze et le deltoïde s’y accrochent : c’est le point de départ de beaucoup de mouvements de bras.',
    vue: [0.15, 0.35, -1], dist: 300,
  },
  acromion: {
    nom: 'Acromion', court: 'Acromion', type: 'os', cat: 'Os',
    resume: 'Le « toit » de l’épaule : un auvent d’os au-dessus de l’articulation.',
    detail: 'C’est le bout plat de l’épine qui dépasse au-dessus de l’épaule. On le palpe facilement : c’est l’angle dur du sommet de l’épaule. La clavicle vient s’y articuler, et le deltoïde s’y fixe (en rouge).',
    fait: 'Sous ce toit passe le tendon du supra-épineux. Quand il frotte trop, l’épaule fait mal : c’est le fameux « syndrome du conflit ».',
    vue: [-0.7, 0.6, -0.5], dist: 300,
  },
  coracoide: {
    nom: 'Processus coracoïde', court: 'Coracoïde', type: 'os', cat: 'Os',
    resume: 'Une griffe d’os qui part vers l’avant — « le bec de corbeau ».',
    detail: 'Ce crochet part du bord supérieur et pointe vers l’avant. Le petit pectoral vient s’y fixer (en bleu), tandis que le biceps court et le coracobrachial en partent (en rouge).',
    fait: 'En grec, « korax » signifie corbeau : les anatomistes trouvaient que ce processus ressemblait à un bec d’oiseau !',
    vue: [-0.45, 0.35, 1], dist: 300,
  },
  glene: {
    nom: 'Cavité glénoïde', court: 'Cavité glénoïde', type: 'cartilage', cat: 'Cartilage',
    resume: 'La coupelle de l’épaule : lisse, bleutée, où pivote la tête de l’humérus.',
    detail: 'Une surface recouverte de cartilage, lisse comme un patin à glace. Elle est entourée d’un bourrelet (le labrum) qui fait l’effet d’un joint étanche. Avec la tête de l’humérus (la « bille »), elle forme la vraie articulation de l’épaule.',
    fait: 'Elle ne mesure que 3 cm alors que la tête de l’humérus en fait 4,5 : la bille est bien plus grosse que la coupelle !',
    vue: [-1, 0.05, 0.25], dist: 260,
  },
  col: {
    nom: 'Col de la scapula', court: 'Col', type: 'os', cat: 'Os',
    resume: 'Le cou étroit qui relie la coupelle au reste de l’omoplate.',
    detail: 'Entre la cavité glénoïde et le corps plat de l’os, le col est l’endroit le plus fin et le plus fragile : c’est souvent là que l’os se fracture quand on tombe sur l’épaule.',
    fait: 'Les chirurgiens posent des vis dans le col pour réparer ces fractures, comme on répare une branche cassée d’un arbre.',
    vue: [-0.75, -0.1, -0.7], dist: 270,
  },
  encoche: {
    nom: 'Encoche scapulaire', court: 'Encoche', type: 'os', cat: 'Os',
    resume: 'Une petite niche dans le bord supérieur de l’os.',
    detail: 'Cette encoche laisse passer un nerf et des vaisseaux sanguins, protégés par un petit ligament qui fait pont au-dessus. On dit alors que l’encoche est devenue un trou.',
    fait: 'Si le nerf s’y fait coincer, les muscles de l’épaule deviennent faibles : c’est le syndrome du canal suprascapulaire.',
    vue: [0, 0.9, -0.45], dist: 240,
  },
  bord_superieur: {
    nom: 'Bord supérieur', court: 'Bord supérieur', type: 'os', cat: 'Os',
    resume: 'Le plus court des trois bords de l’omoplate.',
    detail: 'Il court de l’angle supérieur jusqu’à l’encoche scapulaire, juste avant le processus coracoïde. Il est mince et tranchant.',
    fait: 'C’est sur ce bord que se trouve l’encoche où passe le nerf supra-scapulaire.',
    vue: [0.05, 0.85, -0.5], dist: 280,
  },
  bord_medial: {
    nom: 'Bord médial (vertébral)', court: 'Bord médial', type: 'os', cat: 'Os',
    resume: 'Le bord qui longe ta colonne vertébrale.',
    detail: 'C’est le bord le plus proche de la colonne. Le grand dentelé vient s’y fixer sur la face avant (en bleu) ; les rhomboïdes et une partie du trapèze s’y accrochent sur le dos (en rouge).',
    fait: 'À travers ce bord passent les vaisseaux qui apportent le sang à l’omoplate.',
    vue: [0.4, 0.1, -1], dist: 300,
  },
  bord_lateral: {
    nom: 'Bord latéral (axillaire)', court: 'Bord latéral', type: 'os', cat: 'Os',
    resume: 'Le bord le plus épais, du côté de l’aisselle.',
    detail: 'Il descend de la coupelle jusqu’à l’angle inférieur. Il doit résister aux efforts : c’est pourquoi il est si solide. Le petit rond y prend son origine (en rouge).',
    fait: 'Sa forme épaisse en V fait qu’on le compare souvent à la coque d’une noix.',
    vue: [-0.9, -0.2, -0.4], dist: 300,
  },
  angle_sup: {
    nom: 'Angle supérieur', court: 'Angle supérieur', type: 'os', cat: 'Os',
    resume: 'Le coin du haut de l’omoplate.',
    detail: 'Petit angle arrondi, bien protégé sous les muscles du cou. Le muscle levateur du trapèze y prend son origine (en rouge) : c’est lui qui hausse l’épaule quand tu portes un sac.',
    fait: 'Quand tu fais « mou » de fatigue, c’est ce muscle qui se crispe !',
    vue: [0.3, 0.4, -1], dist: 280,
  },
  angle_inf: {
    nom: 'Angle inférieur', court: 'Angle inférieur', type: 'os', cat: 'Os',
    resume: 'La pointe en bas de l’omoplate.',
    detail: 'Le grand dentelé s’y accroche sur la face avant (bleu) et le grand rond sur la face arrière (rouge). Quand tu lèves le bras, cet angle pivote vers l’extérieur.',
    fait: 'Il se trouve environ à la hauteur de la 7e vertèbre : les kinés s’en servent pour repérer ta colonne du doigt !',
    vue: [0.2, -0.4, -1], dist: 300,
  },
  tubercule_supra: {
    nom: 'Tubercule supraglénoïdal', court: 'Tubercule supra', type: 'os', cat: 'Os',
    resume: 'Petit relief au-dessus de la coupelle : origine du long biceps.',
    detail: 'Ce petit bossage sur le bord supérieur de la coupelle sert d’ancrage au muscle long biceps du bras (en rouge).',
    fait: 'Sa tendinite est fréquente chez les joueurs de hand-ball et de tennis.',
    vue: [-0.75, 0.45, -0.6], dist: 250,
  },
  tubercule_infra: {
    nom: 'Tubercule infraglénoïdal', court: 'Tubercule infra', type: 'os', cat: 'Os',
    resume: 'Petit relief sous la coupelle : origine du long triceps.',
    detail: 'Juste sous la cavité glénoïde, ce relief sert d’ancrage au muscle long triceps du bras (en rouge) — celui qui redresse ton coude.',
    fait: 'Avec le tubercule du dessus, il forme les deux « attaches » de la coupelle, comme deux clous de part et d’autre.',
    vue: [-0.75, -0.4, -0.6], dist: 250,
  },

  /* ---- les loges musculaires ---- */
  fosse_supra: {
    nom: 'Fosse supra-épineuse', court: 'Fosse supra-épineuse', type: 'muscle', cat: 'Origine',
    resume: 'La petite loge au-dessus de l’épine (en rouge).',
    detail: 'Le muscle supra-épineux s’y loge tout entier. Il lance le bras : les tous premiers degrés de l’élévation de l’épaule, c’est lui !',
    fait: 'Cette fosse communique avec le reste de l’os par un petit tunnel où passe un nerf.',
    vue: [0.1, 0.25, -1], dist: 290,
  },
  fosse_infra: {
    nom: 'Fosse infra-épineuse', court: 'Fosse infra-épineuse', type: 'muscle', cat: 'Origine',
    resume: 'La grande loge sous l’épine (en rouge-orange).',
    detail: 'C’est la plus grande surface de la face arrière. Le muscle infra-épineux l’occupe et tourne le bras vers l’extérieur, comme pour dire « non » de la tête.',
    fait: 'Elle est si mince par endroits qu’on peut presque voir à travers l’os au soleil !',
    vue: [0.1, -0.1, -1], dist: 300,
  },
  fosse_subscap: {
    nom: 'Fosse subscapulaire', court: 'Fosse subscapulaire', type: 'muscle', cat: 'Origine',
    resume: 'La grande cuvette du côté qui touche les côtes (en rouge).',
    detail: 'Face avant de l’omoplate, creusée comme une cuillère. Le muscle subscapulaire la remplit : il tourne le bras vers l’intérieur, comme pour dire « oui ».',
    fait: 'C’est le muscle le plus fort de la coiffe des rotateurs — le gardien de l’avant de l’épaule.',
    vue: [-0.1, 0.1, 1], dist: 300,
  },

  /* ---- articulations ---- */
  gleno_hum: {
    nom: 'Articulation gléno-humérale', court: 'Gléno-humérale', type: 'articulation', cat: 'Articulation', artic: true,
    resume: 'La vraie épaule : la bille pivote dans la coupelle.',
    detail: 'La tête de l’humérus (bille) tourne dans la cavité glénoïde de l’omoplate. C’est l’articulation la plus mobile du corps… mais aussi l’une des plus instables !',
    fait: 'Quatre muscles — la coiffe des rotateurs — agissent comme des sangles pour ne jamais laisser la bille s’échapper.',
    vue: [-1, 0.1, 0.3], dist: 300, dx: 34, dy: 42,
  },
  ac_clav: {
    nom: 'Articulation acromio-claviculaire', court: 'Acromio-claviculaire', type: 'articulation', cat: 'Articulation', artic: true,
    resume: 'L’omoplate et la clavicle se rencontrent ici.',
    detail: 'C’est le petit relief dur que tu sens au sommet de l’épaule, entre la clavicle et l’acromion. La clavicle s’y articule comme une petite charnière.',
    fait: 'En chute sur l’épaule, on peut « déboîter » ce point : c’est une entorse de l’articulation acromio-claviculaire.',
    vue: [-0.5, 0.7, -0.4], dist: 280, dx: 4, dy: -32,
  },
  scap_thor: {
    nom: 'Articulation scapulo-thoracique (fausse)', court: 'Scapulo-thoracique', type: 'articulation', cat: 'Articulation', artic: true,
    resume: 'Pas une vraie articulation : l’omoplate glisse sur les côtes !',
    detail: 'Aucun cartilage, aucune poche : l’omoplate se déplace directement sur la cage thoracique, séparée par des muscles (grand dentelé, trapèze) qui servent de coussinets glissants.',
    fait: 'Quand tu lèves le bras, environ la moitié du mouvement vient de l’omoplate qui tourne sur tes côtes !',
    vue: [-0.3, 0.2, 1], dist: 300, dx: -52, dy: 36,
  },

  /* ---- cliquer l'os sans repère ---- */
  scapula: {
    nom: 'L’omoplate (scapula)', court: 'Omoplate', type: 'os', cat: 'Os',
    resume: 'Un os plat, triangulaire, qui glisse sur tes côtes.',
    detail: 'L’omoplate est l’os du haut du dos que tout le monde appelle « omoplate » ou « plat du dos ». Elle relie ton bras à ton squelette : elle ne s’articule avec le reste du squelette que par la clavicle ! Tout le reste est tenu par les muscles.',
    fait: 'Elle pèse seulement 60 à 80 g et mesure environ 19 cm de haut.',
    vue: [0.35, 0.3, -1], dist: 380,
  },
};

const FACTS = [
  'L’omoplate pèse seulement 60 à 80 g : le poids d’un petit smartphone !',
  'Elle mesure environ 19 cm de haut — un peu plus qu’un crayon de bureau.',
  'Elle ne s’articule avec le squelette que par la clavicle : tout le reste est tenu par des muscles !',
  'Sur les 180° d’élévation de ton bras, près de la moitié vient de l’omoplate qui tourne sur les côtes.',
  'Les deux omoplates d’une personne en forme peuvent se rapprocher de 10 cm l’une de l’autre quand elle serre les épaules.',
  'On naît avec une omoplate presque lisse : les crêtes et les fosses se creusent avec l’usage, au fil des années.',
];

const GROUPS = [
  { label: 'L’os', ids: ['epine', 'acromion', 'coracoide', 'glene', 'col', 'encoche',
    'bord_superieur', 'bord_medial', 'bord_lateral', 'angle_sup', 'angle_inf',
    'tubercule_supra', 'tubercule_infra'] },
  { label: 'Les loges musculaires', ids: ['fosse_supra', 'fosse_infra', 'fosse_subscap'] },
  { label: 'Les articulations', ids: ['gleno_hum', 'ac_clav', 'scap_thor'] },
];

/* ---------------------------------------------------------- scène */
const canvas = document.getElementById('canvas');
const viewport = document.getElementById('viewport');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;

const scene = new THREE.Scene();

const camera = new THREE.PerspectiveCamera(38, 1, 1, 6000);
camera.position.set(180, 110, -430);

const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.07;
controls.minDistance = 140;
controls.maxDistance = 1100;
controls.autoRotateSpeed = 1.1;
controls.target.set(0, -5, 0);

/* lumières */
scene.add(new THREE.AmbientLight(0xb8c8e0, 0.35));
const key = new THREE.DirectionalLight(0xfff3e2, 2.7);
key.position.set(170, 230, 130);
scene.add(key);
const fill = new THREE.DirectionalLight(0xc3d8ff, 1.1);
fill.position.set(-220, 70, -170);
scene.add(fill);
const rim = new THREE.DirectionalLight(0xffffff, 1.5);
rim.position.set(-60, 140, 260);
scene.add(rim);

const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.05).texture;
scene.environmentIntensity = 0.5;

/* renderer de labels CSS */
const labelRenderer = new CSS2DRenderer();
labelRenderer.domElement.style.position = 'absolute';
labelRenderer.domElement.style.inset = '0';
labelRenderer.domElement.style.pointerEvents = 'none';
labelRenderer.domElement.style.overflow = 'hidden';
document.getElementById('labels-container').appendChild(labelRenderer.domElement);

/* ---------------------------------------------------------- état */
let model = null;
let modelMesh = null;
let matAnat = null;
let matOs = null;
let mode = 'muscles';
let currentInfo = null;
let factIndex = 0;
const anchors = {};          // id -> THREE.Vector3
const labelByd = {};         // id -> {wrap, pill}
const articLabels = [];
const center = new THREE.Vector3(0, -5, 0);
let jointsGroup = null;
let humerusPivot = null;

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
let downPos = null;

/* ---------------------------------------------------------- vues */
const VIEWS = {
  posterior: { off: [30, 35, -430] },
  anterior: { off: [-30, 35, 430] },
  lateral: { off: [-430, 25, -40] },
  superior: { off: [10, 430, -70] },
  reset: { off: [155, 100, -400] },
};

/* ---------------------------------------------------------- tween caméra */
let tween = null;
function flyTo(pos, tgt, dur = 950) {
  tween = {
    fromP: camera.position.clone(), toP: pos.clone(),
    fromT: controls.target.clone(), toT: tgt.clone(),
    t0: performance.now(), dur,
  };
}
function updateTween(now) {
  if (!tween) return;
  let k = Math.min(1, (now - tween.t0) / tween.dur);
  k = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
  camera.position.lerpVectors(tween.fromP, tween.toP, k);
  controls.target.lerpVectors(tween.fromT, tween.toT, k);
  if (k >= 1) tween = null;
}
function setView(name) {
  const v = VIEWS[name];
  if (!v) return;
  flyTo(
    new THREE.Vector3(...v.off).add(center),
    center.clone(),
  );
}

/* ---------------------------------------------------------- chargement */
const loader = new GLTFLoader();
Promise.all([
  new Promise((res, rej) => loader.load(
    new URL('../assets/scapula.glb', import.meta.url).href, res, undefined, rej)),
  fetch(new URL('./data/landmarks.json', import.meta.url)).then(r => r.json()),
]).then(([gltf, landmarks]) => {
  model = gltf.scene;
  model.traverse(o => {
    if (o.isMesh) {
      modelMesh = o;
      o.material.vertexColors = true;
      o.material.color.set(0xffffff);
      o.material.roughness = 0.55;
      o.material.metalness = 0.0;
      o.material.envMapIntensity = 1.15;
      matAnat = o.material;
    }
  });
  scene.add(model);

  matOs = new THREE.MeshStandardMaterial({
    color: 0xf0e5cf, roughness: 0.62, metalness: 0.0, envMapIntensity: 1.0,
  });

  /* centre du modèle */
  const box = new THREE.Box3().setFromObject(model);
  box.getCenter(center);
  controls.target.copy(center);

  /* ancrages */
  for (const [id, p] of Object.entries(landmarks)) {
    anchors[id] = new THREE.Vector3(p[0], p[1], p[2]);
  }

  buildJoints(landmarks);
  buildLabels(landmarks);
  setMode('muscles');
  setView('reset');

  document.getElementById('loader').classList.add('done');
}).catch(err => {
  console.error(err);
  document.querySelector('#loader p').textContent = 'Erreur de chargement du modèle 😥';
});

/* ---------------------------------------------------------- articulations */
function ghostMat(color, opacity) {
  return new THREE.MeshStandardMaterial({
    color, roughness: 0.5, metalness: 0.0,
    transparent: true, opacity, depthWrite: false,
    envMapIntensity: 1.0,
  });
}

function buildJoints(landmarks) {
  jointsGroup = new THREE.Group();
  jointsGroup.visible = false;

  const boneGhost = ghostMat(0xf5ecd8, 0.62);
  const blueGhost = ghostMat(0x9fd9ee, 0.75);

  /* --- humérus --- */
  const G = new THREE.Vector3(...landmarks.glene);
  const N = new THREE.Vector3(-0.924, 0.099, 0.356).normalize();
  const B = G.clone().addScaledVector(N, -2.5);   // fond de la coupelle
  const HEAD = B.clone().addScaledVector(N, 21);  // centre de la tête

  humerusPivot = new THREE.Group();
  humerusPivot.position.copy(HEAD);

  const head = new THREE.Mesh(new THREE.SphereGeometry(21, 48, 32), boneGhost);
  head.renderOrder = 3;
  humerusPivot.add(head);

  const gt = new THREE.Mesh(new THREE.SphereGeometry(8.5, 24, 18), boneGhost);
  gt.position.set(N.x * 9, N.y * 9 + 10.5, N.z * 9);
  gt.renderOrder = 3;
  humerusPivot.add(gt);

  const lt = new THREE.Mesh(new THREE.SphereGeometry(6, 20, 14), boneGhost);
  lt.position.set(7, -2, 16);
  lt.renderOrder = 3;
  humerusPivot.add(lt);

  const shaftDir = new THREE.Vector3(6, -94, 4).normalize();
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(9.5, 8, 96, 26), boneGhost);
  shaft.position.copy(shaftDir.clone().multiplyScalar(52));
  shaft.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), shaftDir);
  shaft.renderOrder = 3;
  humerusPivot.add(shaft);

  jointsGroup.add(humerusPivot);
  anchors.gleno_hum = HEAD.clone();

  /* --- clavicle --- */
  const clavCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-95, 45, -8),
    new THREE.Vector3(-70, 47, 18),
    new THREE.Vector3(-40, 49, 42),
    new THREE.Vector3(-5, 50, 64),
    new THREE.Vector3(35, 49, 78),
  ]);
  const clav = new THREE.Mesh(new THREE.TubeGeometry(clavCurve, 64, 5.5, 14, false), boneGhost);
  clav.renderOrder = 3;
  jointsGroup.add(clav);
  const endLat = new THREE.Mesh(new THREE.SphereGeometry(6.8, 20, 14), blueGhost);
  endLat.position.copy(clavCurve.getPoint(0));
  endLat.renderOrder = 4;
  jointsGroup.add(endLat);
  const endMed = new THREE.Mesh(new THREE.SphereGeometry(7.5, 20, 14), boneGhost);
  endMed.position.copy(clavCurve.getPoint(1));
  endMed.renderOrder = 4;
  jointsGroup.add(endMed);
  anchors.ac_clav = clavCurve.getPoint(0).clone();

  /* --- cage thoracique fantôme (les côtes) --- */
  const ribsMat = ghostMat(0x9fc3e8, 0.22);
  for (const y of [40, 14, -12, -38, -64]) {
    const pts = [];
    for (let i = 0; i <= 40; i++) {
      const th = 3.76 + (5.19 - 3.76) * (i / 40);
      pts.push(new THREE.Vector3(30 + 140 * Math.cos(th), y, 95 + 80 * Math.sin(th)));
    }
    const rib = new THREE.Mesh(
      new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 48, 3.5, 6, false),
      ribsMat);
    rib.renderOrder = 2;
    jointsGroup.add(rib);
  }
  anchors.scap_thor = new THREE.Vector3(5, 5, 34);

  scene.add(jointsGroup);
}

/* ---------------------------------------------------------- labels */
function makeLabel(id, pos, artic = false) {
  const s = STRUCTURES[id];
  if (!s) return;
  const wrap = document.createElement('div');
  wrap.style.position = 'absolute';
  wrap.style.width = '0';
  wrap.style.height = '0';
  const pill = document.createElement('div');
  pill.className = 'lbl' + (artic ? ' artic' : '');
  pill.textContent = s.court;
  pill.style.left = (16 + (s.dx || 0)) + 'px';
  pill.style.top = (-11 + (s.dy || 0)) + 'px';
  pill.addEventListener('click', e => {
    e.stopPropagation();
    openInfo(id);
    focusStructure(id);
  });
  wrap.appendChild(pill);
  const obj = new CSS2DObject(wrap);
  obj.position.copy(pos);
  labelRenderer.domElement.appendChild(wrap);
  // CSS2DObject gère l'élément : on l'ajoute à la scène pour qu'il soit projecté
  scene.add(obj);
  labelByd[id] = { wrap, pill, obj };
  if (artic) articLabels.push(obj);
  return obj;
}

function buildLabels(landmarks) {
  for (const id of Object.keys(landmarks)) makeLabel(id, anchors[id], false);
  for (const id of ['gleno_hum', 'ac_clav', 'scap_thor']) {
    if (anchors[id]) makeLabel(id, anchors[id], true);
  }
}

/* ---------------------------------------------------------- interactions */
function pick(ev) {
  if (!model) return null;
  const rect = canvas.getBoundingClientRect();
  pointer.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
  pointer.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObject(model, true);
  if (!hits.length) return null;
  const p = hits[0].point;
  let best = null;
  let bd = 30;
  for (const [id, a] of Object.entries(anchors)) {
    if (articLabels.length && STRUCTURES[id]?.artic && mode !== 'articulations') continue;
    const d = p.distanceTo(a);
    if (d < bd) { bd = d; best = id; }
  }
  return best || 'scapula';
}

canvas.addEventListener('pointerdown', ev => { downPos = [ev.clientX, ev.clientY]; });
canvas.addEventListener('pointerup', ev => {
  if (!downPos) return;
  const moved = Math.hypot(ev.clientX - downPos[0], ev.clientY - downPos[1]);
  downPos = null;
  if (moved > 6) return;
  const id = pick(ev);
  if (id) {
    openInfo(id);
    document.getElementById('hint').style.opacity = '0';
  }
});

let lastHover = 0;
canvas.addEventListener('pointermove', ev => {
  const now = performance.now();
  if (now - lastHover < 90) return;
  lastHover = now;
  const id = pick(ev);
  canvas.classList.toggle('hovering', !!id);
  for (const [lid, l] of Object.entries(labelByd)) {
    l.pill.classList.toggle('active', lid === id);
  }
});

/* ---------------------------------------------------------- fiche info */
function openInfo(id) {
  const s = STRUCTURES[id];
  if (!s) return;
  if (s.artic && mode !== 'articulations') setMode('articulations');
  currentInfo = id;
  const card = document.getElementById('infocard');
  card.classList.remove('hidden');
  const badge = document.getElementById('info-badge');
  badge.textContent = s.cat;
  badge.className = 'badge ' + s.type;
  document.getElementById('info-title').textContent = s.nom;
  document.getElementById('info-resume').textContent = s.resume;
  document.getElementById('info-detail').textContent = s.detail;
  document.querySelector('#info-fait p').textContent = s.fait;
  document.querySelectorAll('#struct-list li').forEach(li => {
    li.classList.toggle('active', li.dataset.id === id);
  });
  for (const [lid, l] of Object.entries(labelByd)) {
    l.pill.classList.toggle('active', lid === id);
  }
}

function closeInfo() {
  document.getElementById('infocard').classList.add('hidden');
  currentInfo = null;
  document.querySelectorAll('#struct-list li').forEach(li => li.classList.remove('active'));
  for (const l of Object.values(labelByd)) l.pill.classList.remove('active');
}

function focusStructure(id) {
  const s = STRUCTURES[id];
  const a = anchors[id];
  if (!s || !a) return;
  const dir = new THREE.Vector3(...s.vue).normalize();
  flyTo(a.clone().addScaledVector(dir, s.dist || 300), a.clone(), 1100);
}

document.getElementById('info-close').addEventListener('click', closeInfo);
document.getElementById('info-focus').addEventListener('click', () => {
  if (currentInfo) focusStructure(currentInfo);
});

/* ---------------------------------------------------------- modes */
function setMode(m) {
  mode = m;
  if (modelMesh && matAnat && matOs) {
    modelMesh.material = (m === 'os') ? matOs : matAnat;
  }
  if (jointsGroup) jointsGroup.visible = (m === 'articulations');
  for (const obj of articLabels) obj.visible = (m === 'articulations');
  document.querySelectorAll('.mode-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.mode === m);
  });
}

document.querySelectorAll('.mode-btn').forEach(b => {
  b.addEventListener('click', () => setMode(b.dataset.mode));
});
document.querySelectorAll('.view-btn').forEach(b => {
  b.addEventListener('click', () => setView(b.dataset.view));
});

/* bascules */
const btnLabels = document.getElementById('btn-labels');
const btnRotate = document.getElementById('btn-rotate');
function toggleLabels() {
  const hidden = document.getElementById('labels-container').classList.toggle('labels-hidden');
  btnLabels.classList.toggle('active', !hidden);
}
function toggleRotate() {
  controls.autoRotate = !controls.autoRotate;
  btnRotate.classList.toggle('active', controls.autoRotate);
}
btnLabels.addEventListener('click', toggleLabels);
btnRotate.addEventListener('click', toggleRotate);

window.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeInfo();
  else if (e.key === 'l' || e.key === 'L') toggleLabels();
  else if (e.key === 'r' || e.key === 'R') toggleRotate();
  else if (e.key === '1') setMode('os');
  else if (e.key === '2') setMode('muscles');
  else if (e.key === '3') setMode('articulations');
});

/* ---------------------------------------------------------- liste latérale */
function buildSidebar() {
  const ul = document.getElementById('struct-list');
  for (const g of GROUPS) {
    const lab = document.createElement('li');
    lab.className = 'group-label';
    lab.textContent = g.label;
    ul.appendChild(lab);
    for (const id of g.ids) {
      const s = STRUCTURES[id];
      if (!s) continue;
      const li = document.createElement('li');
      li.dataset.id = id;
      li.dataset.type = s.type;
      li.innerHTML = `<span>${s.nom}</span><span class="cat">${s.cat}</span>`;
      li.addEventListener('click', () => {
        openInfo(id);
        focusStructure(id);
      });
      ul.appendChild(li);
    }
  }
}
buildSidebar();

/* ---------------------------------------------------------- faits */
function showFact() {
  document.getElementById('fact-text').textContent = FACTS[factIndex];
  factIndex = (factIndex + 1) % FACTS.length;
}
document.getElementById('fact-next').addEventListener('click', showFact);
showFact();
setInterval(showFact, 14000);

/* ---------------------------------------------------------- boucle */
function resize() {
  const w = viewport.clientWidth;
  const h = viewport.clientHeight;
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h, false);
  labelRenderer.setSize(w, h);
}
window.addEventListener('resize', resize);
resize();

function animate(now) {
  requestAnimationFrame(animate);
  updateTween(now);
  if (mode === 'articulations' && humerusPivot) {
    const t = now * 0.001;
    humerusPivot.rotation.z = Math.sin(t * 0.55) * 0.17;
    humerusPivot.rotation.y = Math.sin(t * 0.42 + 1.0) * 0.24;
    humerusPivot.rotation.x = Math.sin(t * 0.5 + 2.1) * 0.08;
  }
  controls.update();
  renderer.render(scene, camera);
  labelRenderer.render(scene, camera);
}
requestAnimationFrame(animate);
