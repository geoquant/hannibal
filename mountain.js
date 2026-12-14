// Position units are projected kilometres, x east and y south of the search window's NW corner.
const vertex = `#version 300 es
precision highp float;
uniform sampler2D grid;
uniform vec3 focus;
uniform vec3 eye;
uniform mat3 basis;
uniform vec2 screen;
uniform float span;
uniform float exaggeration;
out vec3 world;
out vec2 uv;
void main(){
  int i=gl_VertexID;
  vec2 p=vec2(i%401,i/401)/200.-1.;
  // Close-spaced central mesh with progressively longer triangles toward the horizon.
  p=p*span+sign(p)*pow(abs(p),vec2(5.))*96.;
  vec2 pos=clamp(focus.xy+p,vec2(.03),vec2(143.97,203.97));
  uv=pos/vec2(144.,204.);
  vec3 encoded=textureLod(grid,uv,0.).rgb;
  float z=dot(encoded.rg,vec2(32.,.125))*0.255;
  world=vec3(pos,z*exaggeration);
  vec3 q=basis*(world-eye);
  gl_Position=vec4(q.xy*screen,q.z*1.00035-.09,q.z);
}`;
const fragment = `#version 300 es
precision highp float;
in vec2 uv;
in vec3 world;
uniform sampler2D grid;
uniform sampler2D mask;
uniform sampler2D paths;
uniform bool showPaths;
uniform float rangeKm;
uniform vec2 origin;
uniform vec3 eye;
uniform float exaggeration;
uniform bool contour;
out vec4 color;
float z(vec2 p){return dot(texture(grid,p).rg,vec2(32.,.125))*0.255;}
float noise(vec2 p){vec3 a=fract(p.xyx*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
void main(){
  vec2 d=1./vec2(textureSize(grid,0));
  vec2 slope=vec2(z(uv+d.x*vec2(1,0))-z(uv-d.x*vec2(1,0)),z(uv+d.y*vec2(0,1))-z(uv-d.y*vec2(0,1)))/.12;
  vec3 normal=normalize(vec3(-slope,1.));
  float sun=clamp(dot(normal,normalize(vec3(-2.,-1.,.95))),0.,1.);
  float depth=length(eye-world);
  float alt=world.z/exaggeration;
  float shadow=texture(grid,uv).b;
  float speck=noise(floor(world.xy*150.))-.5;
  float rock=smoothstep(1.65,2.45,alt+.38*length(slope)+speck*.15);
  float snow=smoothstep(2.75,3.32,alt-.24*length(slope)+speck*.11);
  vec3 albedo=mix(vec3(.24,.36,.27),vec3(.60,.54,.415),rock);
  albedo=mix(albedo,vec3(1.,.98,.93),snow);
  vec3 skylight=vec3(.065,.108,.14)+albedo*vec3(.32,.42,.53)*(.65+.35*normal.z);
  vec3 land=skylight+albedo*vec3(1.16,.97,.75)*pow(sun,.85)*(1.-min(1.,shadow*1.2));
  land+=speck*.055;
  if(shadow>.96)land=vec3(.12,.38,.42);
  float h=alt*10.;
  if(contour)land*=.76+.24*smoothstep(0.,max(.001,fwidth(h)),abs(fract(h+.5)-.5));
  vec3 haze=mix(vec3(.55,.665,.72),vec3(.96,.84,.665),smoothstep(12.,60.,depth));
  land=mix(land,haze,1.-exp(-.038*max(0.,depth-max(2.,rangeKm*.75))));
  if(showPaths){
    float opacity=texture(paths,uv).a;
    land=mix(land,vec3(.51,1.,1.),smoothstep(.04,.53,opacity));
  }
  vec2 pos=(world.xy/.03-origin)/1024.;
  if(min(pos.x,pos.y)>0. && max(pos.x,pos.y)<1.){
    float v=texture(mask,pos).r;
    if(v>.1){
      bool edge=min(min(textureOffset(mask,pos,ivec2(-1,0)).r,textureOffset(mask,pos,ivec2(1,0)).r),min(textureOffset(mask,pos,ivec2(0,-1)).r,textureOffset(mask,pos,ivec2(0,1)).r))<.1;
      land=mix(land,edge?vec3(1.,.94,.57):vec3(1.,.54,.08),edge?.97:v*.88);
    }
  }
  color=vec4(land,1.);
}`;
const limit = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
function shader(gl, type, source) {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, source);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(sh));
  return sh;
}
function mesh(gl) {
  const indices = new Uint32Array(400 * 400 * 6);
  let n = 0;
  for (let y = 0; y < 400; y++)
    for (let x = 0; x < 400; x++) {
      const p = y * 401 + x;
      indices.set([p, p + 401, p + 1, p + 401, p + 402, p + 1], n);
      n += 6;
    }
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices, gl.STATIC_DRAW);
  return n;
}
export async function mountain(canvas, initial, sites, paths) {
  const gl = canvas.getContext("webgl2", {
    alpha: true,
    antialias: true,
    preserveDrawingBuffer: false,
  });
  if (!gl || gl.getParameter(gl.MAX_TEXTURE_SIZE) < 3400) throw Error("WebGL 2 unavailable");
  const program = gl.createProgram();
  gl.attachShader(program, shader(gl, gl.VERTEX_SHADER, vertex));
  gl.attachShader(program, shader(gl, gl.FRAGMENT_SHADER, fragment));
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.enable(gl.DEPTH_TEST);
  const loc = (name) => gl.getUniformLocation(program, name);
  const count = mesh(gl);
  function texture(unit, name, filter) {
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.uniform1i(loc(name), unit);
    for (const direction of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T])
      gl.texParameteri(gl.TEXTURE_2D, direction, gl.CLAMP_TO_EDGE);
    for (const setting of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER])
      gl.texParameteri(gl.TEXTURE_2D, setting, filter);
  }
  const res = await fetch("data/alpine-grid.png");
  if (!res.ok) throw Error("Terrain texture missing");
  const image = await createImageBitmap(await res.blob(), {
    colorSpaceConversion: "none",
    premultiplyAlpha: "none",
  });
  texture(0, "grid", gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
  image.close();
  const overlay = document.createElement("canvas");
  overlay.width = 2400;
  overlay.height = 3400;
  const ctx = overlay.getContext("2d");
  ctx.lineWidth = 2.5;
  ctx.lineJoin = "round";
  for (const path of paths) {
    ctx.beginPath();
    for (const [x, y] of path) ctx.lineTo(x * 5, y * 5);
    ctx.stroke();
  }
  texture(2, "paths", gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, overlay);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  overlay.width = 1;
  texture(1, "mask", gl.NEAREST);
  let yaw = -0.49,
    pitch = 0.49,
    radius = 5.8,
    exaggeration = 1.35,
    contour = false,
    showPaths = false,
    focus = [72, 102, 2],
    anim,
    token;
  const localMask = new Uint8Array(1024 * 1024);
  function mark(site, sites) {
    const left = site.x - 512,
      top = site.y - 512;
    localMask.fill(0);
    for (const s of sites) {
      if (Math.abs(s.x - site.x) > 512 + s.extent || Math.abs(s.y - site.y) > 512 + s.extent)
        continue;
      for (const [x, y, length] of s.spans) {
        const row = y - top;
        if (row < 0 || row >= 1024 || x + length <= left || x >= left + 1024) continue;
        localMask.fill(
          s === site ? 255 : 155,
          row * 1024 + Math.max(x - left, 0),
          row * 1024 + Math.min(1024, x - left + length),
        );
      }
    }
    gl.uniform2f(loc("origin"), left, top);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, 1024, 1024, 0, gl.RED, gl.UNSIGNED_BYTE, localMask);
  }
  function render(now) {
    token = undefined;
    if (anim) {
      const t = Math.min(1, (now - anim.start) / 1100),
        f = t * t * (3 - 2 * t);
      focus = anim.from.map((a, i) => a + (anim.to[i] - a) * f);
      radius = anim.r + (anim.end - anim.r) * f + Math.sin(Math.PI * f) * anim.lift;
      if (t < 1) invalidate();
      else anim = null;
    }
    const [x, y, z] = focus,
      sy = Math.sin(yaw),
      cy = Math.cos(yaw),
      sp = Math.sin(pitch),
      cp = Math.cos(pitch);
    const w = canvas.width,
      h = canvas.height;
    gl.viewport(0, 0, w, h);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniform3f(loc("focus"), x, y, z);
    gl.uniform3f(
      loc("eye"),
      x + radius * sy * cp,
      y + radius * cy * cp,
      z * exaggeration + radius * sp,
    );
    gl.uniformMatrix3fv(loc("basis"), false, [
      cy,
      -sp * sy,
      -cp * sy,
      -sy,
      -sp * cy,
      -cp * cy,
      0,
      cp,
      -sp,
    ]);
    gl.uniform2f(loc("screen"), (1.94 * h) / w, 1.94);
    gl.uniform1f(loc("span"), Math.max(5.4, radius * 0.9));
    gl.uniform1f(loc("exaggeration"), exaggeration);
    gl.uniform1i(loc("contour"), contour ? 1 : 0);
    gl.uniform1i(loc("showPaths"), showPaths ? 1 : 0);
    gl.uniform1f(loc("rangeKm"), radius);
    gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, 0);
  }
  function invalidate() {
    if (!token) token = requestAnimationFrame(render);
  }
  function resize() {
    const density = Math.min(1.6, window.devicePixelRatio);
    canvas.width = Math.max(1, Math.round(canvas.clientWidth * density));
    canvas.height = Math.max(1, Math.round(canvas.clientHeight * density));
    invalidate();
  }
  new ResizeObserver(resize).observe(canvas);
  resize();
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  function fly(site, sites, animate = true) {
    if (!site) {
      anim = null;
      localMask.fill(0);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 1024, 1024, gl.RED, gl.UNSIGNED_BYTE, localMask);
      invalidate();
      return;
    }
    mark(site, sites);
    const to = [(site.x + 0.5) * 0.03, (site.y + 0.5) * 0.03, site.alt / 1000];
    const end = showPaths ? 28 : limit(site.extent * 0.084, 3.7, 15);
    const distance = Math.hypot(to[0] - focus[0], to[1] - focus[1]);
    if (animate && !reduced.matches && distance > 1) {
      anim = {
        from: focus,
        to,
        start: performance.now(),
        r: radius,
        end,
        lift: Math.min(38, distance * 0.35),
      };
    } else {
      focus = to;
      radius = end;
      anim = null;
    }
    invalidate();
  }
  function stop() {
    if (anim) {
      focus = anim.to;
      radius = anim.end;
      anim = null;
    }
  }
  function orbit(dx, dy) {
    stop();
    yaw += dx;
    pitch = limit(pitch + dy, 0.24, 1.565);
    invalidate();
  }
  function zoom(factor) {
    stop();
    radius = limit(radius * factor, 1, 42);
    invalidate();
  }
  const touches = new Map();
  let previous;
  canvas.onpointerdown = (e) => {
    canvas.setPointerCapture(e.pointerId);
    touches.set(e.pointerId, [e.clientX, e.clientY]);
    previous = null;
  };
  canvas.onlostpointercapture = (e) => {
    touches.delete(e.pointerId);
    previous = null;
  };
  canvas.onpointermove = (e) => {
    const old = touches.get(e.pointerId);
    if (!old) return;
    touches.set(e.pointerId, [e.clientX, e.clientY]);
    if (touches.size === 1) orbit((old[0] - e.clientX) * 0.005, (e.clientY - old[1]) * 0.004);
    else {
      const [a, b] = touches.values();
      const gap = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (previous && gap) zoom(previous / gap);
      previous = gap;
    }
  };
  canvas.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      zoom(Math.exp(limit(e.deltaY, -120, 120) * 0.002));
    },
    { passive: false },
  );
  canvas.onkeydown = (e) => {
    const v = {
      ArrowRight: [0.12, 0],
      ArrowLeft: [-0.12, 0],
      ArrowUp: [0, 0.09],
      ArrowDown: [0, -0.09],
    }[e.key];
    if (v) {
      e.preventDefault();
      orbit(...v);
    } else if (e.key === "+" || e.key === "-") zoom(e.key === "+" ? 0.8 : 1.25);
  };
  fly(initial, sites, false);
  return {
    fly,
    orbit,
    zoom,
    reset(s, sites) {
      pitch = 0.49;
      yaw = -0.49;
      fly(s, sites, false);
    },
    reveal(value, s, sites) {
      showPaths = value;
      pitch = value ? 1.12 : 0.49;
      yaw = value ? 0 : -0.49;
      fly(s, sites, false);
    },
    lines(value) {
      contour = value;
      invalidate();
    },
    vertical(value) {
      exaggeration = value;
      invalidate();
    },
  };
}
