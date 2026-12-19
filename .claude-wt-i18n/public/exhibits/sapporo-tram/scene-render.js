function preload(path) {
  const image = new Image();
  image.src = asset(path);
  return image.decode();
}

function position(element, x, y, width, height) {
  Object.assign(element.style, {
    left: `${x}px`, top: `${y}px`, width: `${width}px`, height: `${height}px`,
  });
}

function sceneImage(path, box) {
  const image = new Image();
  image.src = asset(path);
  image.alt = "";
  image.className = "scene-layer";
  image.draggable = false;
  const [l, t, r, b] = box;
  position(image, l, t, r-l, b-t);
  return image;
}

function projectPlane(quad, width, height) {
  // Transform one texture corner-to-corner using the same homography as the build.
  const [[x0,y0],[x1,y1],[x2,y2],[x3,y3]] = quad;
  const dx1 = x1-x2;
  const dx2 = x3-x2;
  const dx3 = x0-x1+x2-x3;
  const dy1 = y1-y2;
  const dy2 = y3-y2;
  const dy3 = y0-y1+y2-y3;
  const det = dx1*dy2-dx2*dy1;
  const g = (dx3*dy2-dx2*dy3)/det;
  const h = (dx1*dy3-dx3*dy1)/det;
  const a = x1-x0+g*x1;
  const b = x3-x0+h*x3;
  const d = y1-y0+g*y1;
  const e = y3-y0+h*y3;
  return `matrix3d(${[a/width,d/width,0,g/width,b/height,e/height,0,h/height,0,0,1,0,x0,y0,0,1].join(",")})`;
}

// Contours traced on the registered old-car inspection view. Both print layers
// share this mask so the rear extension has the same rolled metal edge as the flank.
function oldPrintSurface(world) {
  const layer = document.createElement("div");
  position(layer,0,0,...data.size);
  layer.style.position = "absolute";
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 1024">
    <defs>
      <filter id="trim" x="-5%" y="-12%" width="110%" height="124%"><feGaussianBlur stdDeviation="1.35"/></filter>
      <linearGradient id="bend"><stop stop-color="white" stop-opacity=".40"/>
        <stop offset=".014" stop-color="white" stop-opacity=".82"/><stop offset=".036" stop-color="white"/>
        <stop offset=".954" stop-color="white"/><stop offset=".982" stop-color="white" stop-opacity=".88"/>
        <stop offset="1" stop-color="white" stop-opacity=".45"/></linearGradient>
      <mask id="joints"><rect width="1366" height="695" fill="white"/>
        <path d="M201 293L208 595 M255 454L256 589 M300 312L304 587 M945 294L949 563 M1048 292L1048 554 M1230 287L1229 547"
          fill="none" stroke="black" stroke-width="3.2" opacity=".83"/>
        <path d="M128 469L134 595 M1301 415L1300 542" fill="none" stroke="black" stroke-width="5" opacity=".48"/>
      </mask>
    </defs>
    <g transform="translate(14 369) scale(${978/1366} ${497/695})">
      <g filter="url(#trim)" mask="url(#joints)">
        <path fill="url(#bend)" d="M138 297 Q160 291 201 290 L1228 272 Q1277 271 1293 276
          L1303 417 L1299 541 L1255 545 L1253 519 Q1252 507 1241 507
          L1070 513 Q1057 514 1054 528 L1047 555 L588 579 L585 544 Q584 532 574 533
          L337 543 Q320 544 318 559 L313 590 L134 600 Q125 596 124 582 L123 467 Z"/>
      </g>
    </g></svg>`;
  layer.style.maskImage = `url("data:image/svg+xml,${encodeURIComponent(svg)}")`;
  layer.style.maskSize = "100% 100%";
  world.append(layer);
  return layer;
}

function addPanel(world, name, car, brand) {
  const [, , w, h] = data.atlas[car].box;
  const plane = document.createElement("div");
  plane.className = "ad-plane";
  position(plane,0,0,w,h);
  plane.style.transform = projectPlane(data.views[name].panels[car],w,h);
  const image = new Image();
  image.alt = "";
  image.draggable = false;
  setPanel(image,car,brand);
  plane.append(image);
  world.append(plane);
  return {image,car};
}

function setPanel(image, car, brand) {
  const file = asset(brand.file);
  if (image.src.endsWith(file.slice(1))) return;
  const [x,y,sourceWidth,sourceHeight] = brand.textureRows[car];
  const [,,width,height] = data.atlas[car].box;
  const sx = width/sourceWidth;
  const sy = height/sourceHeight;
  position(image,-x*sx,-y*sy,brand.textureSize[0]*sx,brand.textureSize[1]*sy);
  image.src = file;
}

