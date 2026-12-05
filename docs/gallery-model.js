/* Classic entry point. No model, poster or Three.js request until the panel mounts. */
(() => {
  'use strict';
  const base = new URL('.', document.currentScript.src);
  const url = path => new URL(path, base).href;
  let modules;
  function loadRenderer() {
    if (!modules) {
      // The locally vendored Three addons use the bare 'three' specifier.
      const map = document.createElement('script');
      map.type = 'importmap';
      map.textContent = JSON.stringify({imports:{three:url('vendor/three/three.module.min.js')}});
      document.head.append(map);
      modules = Promise.all([import(url('vendor/three/three.module.min.js')),
        import(url('vendor/three/loaders/GLTFLoader.js')), import(url('vendor/three/RoomEnvironment.js'))]);
    }
    return modules;
  }
  function release(root) {
    const resources = new Set();
    root?.traverse(node => {
      if (node.geometry) resources.add(node.geometry);
      for (const mat of [].concat(node.material || [])) {
        resources.add(mat);
        Object.values(mat).forEach(value => { if (value?.isTexture) resources.add(value); });
      }
    });
    for (const item of resources) { item.source?.data?.close?.(); item.dispose(); }
  }
  window.mountGalleryModel = function mountGalleryModel(host, entry, record) {
    const slug = entry.id;
    const wrap = document.createElement('section'), stage = document.createElement('div');
    const poster = document.createElement('img'), status = document.createElement('p'), bar = document.createElement('div');
    wrap.className = 'gallery-model'; wrap.setAttribute('aria-label', `${entry.name} interactive model`);
    stage.style.cssText = 'position:relative;width:100%;height:clamp(220px,46vh,480px);background:#17202a;border-radius:8px;overflow:hidden';
    poster.alt = `Rendered view of the ${entry.name} collectible model`;
    poster.style.cssText = 'width:100%;height:100%;object-fit:contain';
    stage.append(poster); wrap.append(stage, status, bar); host.replaceChildren(wrap);
    status.setAttribute('role','status'); status.textContent = 'Loading the collectible model…';
    bar.style.cssText = 'display:flex;flex-wrap:wrap;gap:.5rem';
    const button = text => { const b = document.createElement('button'); b.type='button'; b.textContent=text; b.disabled=true; bar.append(b); return b; };
    const open = button('Open lid'), play = button('Play rotation'), reset = button('Reset view');
    const controller = new AbortController(), {signal} = controller;
    const on = (target, name, fn) => target.addEventListener(name, fn, {signal});
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    let disposed=false, failed=false, renderer, env, root, resize, frame=0;
    const stop = () => {
      controller.abort(); clearTimeout(timeout); cancelAnimationFrame(frame); resize?.disconnect();
      release(root); root=null; env?.dispose(); env=null;
      if (renderer) { renderer.domElement.remove(); renderer.dispose(); renderer.forceContextLoss(); renderer=null; }
    };
    function fail() {
      if (disposed || failed) return;
      failed=true; stop(); poster.hidden=false; poster.style.display=''; bar.hidden=true; bar.style.display='none';
      status.textContent=poster.complete && !poster.naturalWidth ? '3D and rendered poster unavailable.' : '3D unavailable — rendered model poster.';
    }
    poster.onerror=()=>{if(failed)status.textContent='3D and rendered poster unavailable.';};
    const timeout=setTimeout(fail, 20000);
    async function init() {
      if (!/^[a-z0-9-]+$/.test(slug)) throw Error('Invalid model ID');
      const prefix='assets/gallery/models/'+slug;
      poster.src=url(prefix+'.jpg');
      const get=async path=>{const r=await fetch(url(path),{signal}); if(!r.ok)throw Error('Asset unavailable'); return r;};
      const index=await (await get('assets/gallery/models/index.json')).json(), asset=index[slug];
      if (!asset || !record || asset.sha256!==record.model_sha256 || asset.design_version!==record.design_version || asset.src!==prefix+'.glb') throw Error('Record/model mismatch');
      const [[T,{GLTFLoader},{RoomEnvironment}],data]=await Promise.all([loadRenderer(),get(asset.src).then(r=>r.arrayBuffer())]);
      const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),n=>n.toString(16).padStart(2,'0')).join('');
      if (digest!==asset.sha256 || data.byteLength!==asset.bytes) throw Error('Model integrity mismatch');
      if(signal.aborted)return;
      const gltf=await new GLTFLoader().parseAsync(data,'');
      if(signal.aborted){release(gltf.scene);return;}
      root=gltf.scene;
      const lid=root.getObjectByName('Lid_Hinge'), latch=root.getObjectByName('Latch_Pivot');
      if(!lid || !latch)throw Error('Missing rig');
      // Detect unavailable WebGL before Three reports a renderer construction error.
      // Reuse the same context so opening a box never allocates a second one.
      const surface=document.createElement('canvas');
      const context=surface.getContext('webgl2',{antialias:true,alpha:true,depth:true,stencil:false,premultipliedAlpha:true,powerPreference:'default'});
      if (!context) throw Error('WebGL unavailable');
      renderer=new T.WebGLRenderer({canvas:surface,context,antialias:true,alpha:true});
      renderer.setPixelRatio(Math.min(devicePixelRatio,2)); renderer.toneMapping=T.ACESFilmicToneMapping; renderer.toneMappingExposure=1.2;
      const canvas=renderer.domElement; canvas.tabIndex=0; canvas.setAttribute('aria-label', `${entry.name} 3D view. Use arrow keys or drag to rotate.`);
      canvas.style.cssText='display:block;width:100%;height:100%;touch-action:none;cursor:grab';
      const scene=new T.Scene(), camera=new T.PerspectiveCamera(36,1,.1,100);
      const pmrem=new T.PMREMGenerator(renderer), room=new RoomEnvironment();
      try{env=pmrem.fromScene(room,.04);}finally{room.dispose();pmrem.dispose();}
      scene.environment=env.texture; scene.environmentIntensity=.22;
      scene.add(root,new T.HemisphereLight(0xc9e4ff,0x242526,2));
      for(const [color,power,x,y,z] of [[0xe3efff,4,-3,6,5],[0xffcc8c,3,3,4,-3]]){
        const light=new T.DirectionalLight(color,power); light.position.set(x,y,z); scene.add(light);
      }
      // Preserve the existing gallery view for versions without an authored camera.
      const focusY=.95, profile=asset.camera;
      const [x,y,z]=profile?.position || [0,focusY,1];
      const startYaw=profile?Math.atan2(x,z):-.59, startPitch=profile?Math.atan2(y-focusY,Math.hypot(x,z)):.33;
      const closedDistance=profile?Math.hypot(x,y-focusY,z):8.85, openGain=profile?.open_distance_gain??.15;
      let yaw=startYaw,pitch=startPitch,progress=0,target=0,rotating=!reduced.matches,pointer=null,last=0;
      function labels(){play.textContent=rotating?'Pause rotation':'Play rotation';open.textContent=target?'Close lid':'Open lid';}
      function draw(){
        latch.rotation.x=-80*Math.PI/180*Math.min(1,progress/.25);
        lid.rotation.x=-105*Math.PI/180*Math.max(0,(progress-.25)/.75);
        const focus=focusY+.95*progress, distance=closedDistance*(1+openGain*progress)/Math.min(1,camera.aspect/1.05);
        camera.position.set(distance*Math.cos(pitch)*Math.sin(yaw),focus+distance*Math.sin(pitch),distance*Math.cos(pitch)*Math.cos(yaw));
        camera.lookAt(0,focus,0); renderer.render(scene,camera);
      }
      function schedule(){if(!frame && !signal.aborted)frame=requestAnimationFrame(tick);}
      function tick(now){
        frame=0; const dt=last?Math.min(.05,(now-last)/1000):0;last=now;
        if(rotating)yaw+=dt*.16;
        progress=reduced.matches?target:progress+Math.sign(target-progress)*Math.min(Math.abs(target-progress),dt/.95);
        draw();if(rotating||progress!==target)schedule();else last=0;
      }
      function orient(dx,dy){rotating=false; yaw+=dx; pitch=Math.min(1.35,Math.max(.02,pitch+dy));labels();schedule();}
      on(canvas,'pointerdown',e=>{if(pointer || e.button!==0)return;canvas.setPointerCapture(e.pointerId);pointer={id:e.pointerId,x:e.clientX,y:e.clientY};orient(0,0);});
      on(canvas,'pointermove',e=>{if(pointer?.id!==e.pointerId)return;orient((pointer.x-e.clientX)*.009,(e.clientY-pointer.y)*.008);pointer.x=e.clientX;pointer.y=e.clientY;});
      for(const ev of ['pointerup','pointercancel','lostpointercapture'])on(canvas,ev,e=>{if(pointer?.id===e.pointerId)pointer=null;});
      on(canvas,'keydown',e=>{const step={ArrowLeft:[-.15,0],ArrowRight:[.15,0],ArrowUp:[0,.1],ArrowDown:[0,-.1]}[e.key];if(step){e.preventDefault();orient(...step);}});
      on(canvas,'webglcontextlost',e=>{e.preventDefault();fail();});
      on(play,'click',()=>{rotating=!rotating;labels();schedule();});
      on(open,'click',()=>{rotating=false;target=1-target;labels();schedule();});
      on(reset,'click',()=>{yaw=startYaw;pitch=startPitch;rotating=false;target=progress=0;labels();schedule();});
      on(reduced,'change',()=>{if(reduced.matches)rotating=false;labels();schedule();});
      function fit(){let w=Math.max(1,stage.clientWidth), h=Math.max(1,stage.clientHeight); renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();draw();}
      stage.append(canvas); fit(); poster.hidden=true; poster.style.display='none';
      resize=new ResizeObserver(()=>{if(!signal.aborted)fit();}); resize.observe(stage);
      status.textContent='Drag or use arrow keys to rotate.';
      for(const b of [open,play,reset])b.disabled=false;
      clearTimeout(timeout);labels();schedule();
    }
    init().catch(fail);
    return ()=>{if(disposed)return;disposed=true;stop();poster.onerror=null;wrap.remove();};
  };
})();
