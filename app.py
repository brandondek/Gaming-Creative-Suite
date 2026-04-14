"""RIFT Pipeline Manager v2 — batch processing, quality scoring, Blender optimization."""
import os,json,asyncio,time,base64,shutil
from pathlib import Path
from typing import Optional,List
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI,HTTPException,UploadFile,File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

BASE=Path(__file__).parent
CONCEPTS=BASE/"concepts"; MODELS3D=BASE/"models3d"; OPTIMIZED=BASE/"optimized"; OUTPUTS=BASE/"outputs"; BLENDER_S=BASE/"blender_scripts"; STATE_F=BASE/"pipeline_state.json"
for d in[CONCEPTS,MODELS3D,OPTIMIZED,OUTPUTS,BLENDER_S]:d.mkdir(exist_ok=True)

def log(m):
    t=time.strftime("%H:%M:%S");print(f"[{t}] {m}")
    with open(BASE/"pipeline.log","a") as f:f.write(f"[{t}] {m}\n")

# ── Factions loaded from external file or inline ──
FACTIONS_FILE=BASE/"factions.json"

def _default_factions():
    return {"resistance":{"name":"The Resistance","era":"Modern Era (2020s-2030s)","color":"#D4A017","prefix":"military sci-fi style, olive drab and gunmetal gray palette, glowing amber energy accents","negative":"blurry, low quality, cropped, text, watermark, multiple characters, busy background, gradient background, shadows on ground, extra limbs, deformed, cut off","units":[{"sc2":"SCV","name":"Reclaimer","role":"Worker / Builder","desc":"Stocky powered exosuit with industrial yellow hazard markings, welding torch on right arm, magnetic clamp on left, small backpack-mounted ancient energy converter glowing amber, hard hat helmet"},{"sc2":"Marine","name":"Warden","role":"Basic Infantry","desc":"Soldier in bulky ballistic armor with ancient energy-charged rifle, olive and gunmetal armor plates with amber energy lines, enclosed helmet with glowing visor slit"},{"sc2":"Marauder","name":"Breacher","role":"Anti-Armor Infantry","desc":"Heavily armored suit twice Marine bulk, dual shoulder-mounted concussive grenade launchers powered by ancient energy cells, thick chest plate with hazard chevrons"},{"sc2":"Reaper","name":"Drifter","role":"Jet Pack Raider","desc":"Lightweight scout in sleek dark tactical gear, twin pistols, compact jet pack with ancient energy thrusters glowing amber, night-ops visor"},{"sc2":"Ghost","name":"Specter","role":"Stealth Sniper","desc":"Slender operative in adaptive camo suit, long-barrel anti-materiel rifle with ancient energy scope, hood and face mask, circuit patterns on forearms"},{"sc2":"Hellion","name":"Scorcher","role":"Fast Attack Vehicle","desc":"Four-wheeled armored buggy with turret-mounted flamethrower fed by ancient energy tank, desert tan with scorch marks, roll cage"},{"sc2":"Siege Tank","name":"Bulwark","role":"Siege Artillery","desc":"Heavy tracked tank with massive dual-mode cannon, ancient energy capacitors glow along barrel in siege mode, olive drab with white unit numbers"},{"sc2":"Thor","name":"Titan","role":"Heavy Assault Mech","desc":"Massive bipedal mech 3x Marine height, dual arm autocannons, shoulder missile pods, ancient energy reactor visible through chest vents"},{"sc2":"Viking","name":"Valkyrie","role":"Transform Air/Ground","desc":"Sleek fighter jet transforming into walking mech, swept wings, twin engines, nose-mounted guns, gunmetal with amber highlights"},{"sc2":"Medivac","name":"Lifeline","role":"Transport Healer","desc":"Bulky VTOL dropship with four tilt-rotors, red cross markings, ancient energy healing emitters underneath"},{"sc2":"Banshee","name":"Wraith","role":"Cloaked Air Attack","desc":"Sleek stealth aircraft with angular faceted surfaces, twin underwing missile pods, dark matte finish, amber energy lines"},{"sc2":"Battlecruiser","name":"Dreadnought","role":"Capital Ship","desc":"Massive flying warship with multiple gun turrets, bridge tower, ancient energy drive glowing from rear thrusters"},{"sc2":"Raven","name":"Sentinel","role":"Detector Drone","desc":"Small hovering surveillance drone with central sensor eye, four rotor arms, amber energy scanner dish"}]},"ascended":{"name":"The Ascended","era":"Pre-History (Atlantis Era)","color":"#00D4FF","prefix":"ethereal crystalline style, translucent energy beings, white and pale gold crystal palette, glowing cyan energy, sacred geometry, floating components","negative":"blurry, low quality, cropped, text, watermark, multiple characters, busy background, gradient background, shadows, extra limbs, deformed, cut off, organic skin","units":[{"sc2":"Probe","name":"Spark","role":"Worker / Builder","desc":"Small floating crystal pyramid with central energy core, orbiting crystal fragments, projects construction beams"},{"sc2":"Zealot","name":"Warbringer","role":"Melee Infantry","desc":"Humanoid energy being in crystalline exoskeleton, two forearm energy blades, swirling cyan energy body, geometric helmet with single energy eye"},{"sc2":"Stalker","name":"Phasewalker","role":"Ranged / Blink","desc":"Four-legged crystal construct walker with particle beam weapon, elegant crystalline strut legs, intense cyan core"},{"sc2":"Sentry","name":"Aegis","role":"Shield Support","desc":"Floating crystal sphere with orbiting energy ring, projects force fields, lens-like crystals on surface"},{"sc2":"High Templar","name":"Archweaver","role":"Spellcaster","desc":"Tall robed energy figure with intense light under crystalline hood, crystal staff, swirling energy vortex at feet"},{"sc2":"Dark Templar","name":"Voidshade","role":"Stealth Assassin","desc":"Dark energy being in deep indigo and black, crouched stance, curved energy scythe, dark angular crystal armor, shadow wisps"},{"sc2":"Immortal","name":"Bastion","role":"Heavy Anti-Armor","desc":"Squat crystal construct on two thick legs, twin heavy energy cannons, massive frontal crystal barrier shield"},{"sc2":"Colossus","name":"Obelisk","role":"Siege Walker","desc":"Extremely tall four-legged walker on crystal stilt legs, thermal lances from small head at top"},{"sc2":"Observer","name":"Oracle Eye","role":"Detector Scout","desc":"Tiny floating crystal eye with rotating ring of crystal shards, very faint energy signature"},{"sc2":"Warp Prism","name":"Nexus Shard","role":"Transport","desc":"Elongated diamond crystal vessel, opens to deploy units, pure energy interior"},{"sc2":"Phoenix","name":"Starweaver","role":"Light Air Fighter","desc":"Sleek crescent crystal flyer with forward-curving wings, energy bolts from wingtips"},{"sc2":"Void Ray","name":"Prism Lance","role":"Beam Air Unit","desc":"Long narrow crystal ship with massive focusing lens, multiple prisms along spine"},{"sc2":"Carrier","name":"Constellation","role":"Capital Ship","desc":"Massive ring-shaped crystal mothership, deploys interceptor drones, geometric patterns"}]},"chronarch":{"name":"The Chronarch Imperium","era":"Far Future (3000+ CE)","color":"#8B00FF","prefix":"bio-mechanical cybernetic style, dark chitin and chrome fused with glowing violet circuitry, insectoid predatory silhouettes with tech augmentation","negative":"blurry, low quality, cropped, text, watermark, multiple characters, busy background, gradient background, shadows, extra limbs beyond design, deformed, cut off, cute","units":[{"sc2":"Drone","name":"Harvester","role":"Worker / Builder","desc":"Small cybernetic insectoid with four mechanical legs, two organic harvesting arms, cybernetic eye cluster, chitinous back with violet circuits"},{"sc2":"Zergling","name":"Ripper","role":"Melee Swarm","desc":"Small fast quadruped predator with cybernetic leg enhancers, chrome blade forelimbs, mechanical teeth, violet energy along spine"},{"sc2":"Baneling","name":"Blight Drone","role":"Suicide Bomb","desc":"Bloated spherical organism with transparent bio-tech membrane showing volatile violet fluid, small mechanical legs"},{"sc2":"Roach","name":"Carapacian","role":"Armored Ranged","desc":"Heavily armored cybernetic beetle, thick chitin with chrome inserts, acid cannon fused into head, six short legs"},{"sc2":"Hydralisk","name":"Spineweaver","role":"Core Ranged","desc":"Upright serpentine creature with mechanical spine launchers, cybernetic ribcage, cobra hood crest, chrome bone spines"},{"sc2":"Infestor","name":"Neurovore","role":"Spellcaster","desc":"Slug-like organism with massive exposed cybernetic brain dome, neural tentacles, anti-grav implants, violet brain pulses"},{"sc2":"Mutalisk","name":"Shriekwing","role":"Flying Harasser","desc":"Winged bio-mechanical flyer, bat-like membrane wings on chrome bone struts, tail plasma weapon, violet energy trails"},{"sc2":"Corruptor","name":"Nullifier","role":"Anti-Air","desc":"Heavy cybernetic manta ray flyer, targeting arrays, ventral bio-missile tubes, mechanical eyes underneath"},{"sc2":"Brood Lord","name":"Genesis Leviathan","role":"Siege Air","desc":"Massive flying creature with bio-factory abdomen spawning organisms, giant wings, cybernetic sensor crown"},{"sc2":"Overlord","name":"Overseer Barge","role":"Supply Transport","desc":"Large floating bio-mechanical jellyfish, bulbous gas sac, trailing mechanical tentacles, violet bioluminescence"},{"sc2":"Queen","name":"Matriarch","role":"Base Defense","desc":"Large cybernetic centaur-insect, humanoid upper body four arms, insectoid lower body six legs, neural spine crown"},{"sc2":"Ultralisk","name":"Apex Behemoth","role":"Heavy Melee","desc":"Enormous quadruped bio-mechanical beast, chrome tusk blades, layered chitin and metal armor, cybernetic brain in skull"}]}}

if FACTIONS_FILE.exists():
    FACTIONS=json.loads(FACTIONS_FILE.read_text())
else:
    FACTIONS=_default_factions()
    FACTIONS_FILE.write_text(json.dumps(FACTIONS,indent=2))

STAGES=["prompt","concept","3d_model","rigging","export"]

# In-memory progress tracking for ComfyUI generation
COMFY_PROGRESS={} # key -> {"current_image":1,"total_images":4,"step":0,"total_steps":20,"status":"queued|generating|done","prompt_id":"","node":""}

def _safe_task(coro, s, fk, un):
    """Wrap a stage coroutine so unhandled exceptions still update state to 'error'."""
    async def wrapper():
        try:
            await coro
        except Exception as e:
            try:
                k=f"{fk}:{un}";us=s["units"].get(k)
                if us and us.get("status")=="working":
                    us["error"]=str(e);us["status"]="error"
                    hist(us,f"Error: {e}");log(f"[{un}] UNHANDLED ERROR: {e}")
                    save_state(s)
            except: log(f"[{un}] Failed to save error state: {e}")
    return asyncio.create_task(wrapper())

def load_state():
    if STATE_F.exists(): return json.loads(STATE_F.read_text())
    return {"units":{},"config":{"claude_key":"","meshy_key":"","tripo_key":"","comfyui_url":"http://127.0.0.1:8188","blender_path":"blender","auto_quality_threshold":7,"batch_parallel":2,"flux_unet":"flux1-dev.safetensors","flux_clip1":"clip_l.safetensors","flux_clip2":"t5xxl_fp8_e4m3fn.safetensors","flux_vae":"ae.safetensors","flux_steps":30,"flux_guidance":3.5,"flux_weight_dtype":"default"},"batch_jobs":{},"log":[]}

def save_state(s): STATE_F.write_text(json.dumps(s,indent=2))

def get_us(s,fk,un):
    k=f"{fk}:{un}"
    if k not in s["units"]:
        s["units"][k]={"stage":"prompt","status":"idle","prompt":"","refined_prompt":"","concept_images":[],"selected_concept":"","quality_scores":{},"model_3d_url":"","model_3d_path":"","optimized_path":"","rigged_path":"","exported_path":"","task_id":"","error":"","history":[]}
    # Auto-discover concept images from disk that aren't in state yet
    us=s["units"][k]
    slug=un.lower().replace(" ","_")
    disk_imgs=[f.name for f in CONCEPTS.iterdir() if f.is_file() and f.suffix.lower() in ('.png','.jpg','.jpeg','.webp') and (f.name.startswith(f"rift_{slug}_") or f.name.startswith(f"{slug}_"))]
    if disk_imgs:
        existing=us.get("concept_images",[])
        us["concept_images"]=list(dict.fromkeys(existing+sorted(disk_imgs,key=lambda n:(CONCEPTS/n).stat().st_mtime)))
    return us

def hist(us,m): us.setdefault("history",[]).append({"t":time.strftime("%H:%M:%S"),"m":m})
def slog(s,m): s.setdefault("log",[]).append({"t":time.strftime("%H:%M:%S"),"m":m}); s["log"]=s["log"][-200:]

# ── API helpers ──
async def claude_call(key,prompt,mt=800):
    async with httpx.AsyncClient(timeout=90) as c:
        r=await c.post("https://api.anthropic.com/v1/messages",headers={"x-api-key":key,"content-type":"application/json","anthropic-version":"2023-06-01"},json={"model":"claude-sonnet-4-20250514","max_tokens":mt,"messages":[{"role":"user","content":prompt}]})
        return r.json()["content"][0]["text"].strip()

async def claude_with_image(key,prompt,img_path,mt=800):
    b64=base64.b64encode(img_path.read_bytes()).decode()
    mt_type="image/png" if img_path.suffix==".png" else "image/jpeg"
    async with httpx.AsyncClient(timeout=90) as c:
        r=await c.post("https://api.anthropic.com/v1/messages",headers={"x-api-key":key,"content-type":"application/json","anthropic-version":"2023-06-01"},json={"model":"claude-sonnet-4-20250514","max_tokens":mt,"messages":[{"role":"user","content":[{"type":"image","source":{"type":"base64","media_type":mt_type,"data":b64}},{"type":"text","text":prompt}]}]})
        return r.json()["content"][0]["text"].strip()

async def refine_prompt(key,fd,ud):
    tc=fd.get("team_color",{})
    tc_section=f"\n- Team Color: Use bright vivid magenta (#FF00FF) for designated team-color areas. {tc.get('prompt_hint','')} These areas will be recolored per-player in the game engine." if tc else ""
    # Transparency sentinel: any transparent/glass/visor areas should be rendered in bright cyan
    transparency_section="\n- Transparency: Any transparent, glass, visor, dome, or see-through areas must be rendered in bright solid cyan (#00FFFF). This cyan color will be detected and converted to transparency in the 3D model. The cyan must be flat and solid, not blended."
    sg=fd.get("style_guide","")
    sg_section=f"\n- Art Direction: {sg}" if sg else ""
    return await claude_call(key,f"""Expert AI image prompt engineer for game concept art → 3D model conversion.
Generate optimized FLUX prompt for:
- Game: RIFT (RTS like StarCraft 2)
- Faction: {fd['name']} ({fd['era']})
- Unit: {ud['name']} ({ud['role']}, SC2: {ud['sc2']})
- Visual: {ud['desc']}
- Style: {fd['prefix']}{sg_section}{tc_section}{transparency_section}
Requirements: pure white background, entire manifestation visible within frame with padding, 3/4 front view, single centered, studio lighting, isometric.
CRITICAL FLUX RULES:
- NEVER use words: person, human, figure, character, being, entity, warrior, soldier as the subject
- NEVER use negative instructions (no "without X", no "no X") — FLUX ignores negatives and focuses on the negated word
- Instead describe what IS there using positive replacement language
- Use verbs of flux: coalescing, dissipating, erupting, phasing, streaming, unraveling
- Frame the subject as a phenomenon/formation/manifestation, not a creature
- TRANSPARENCY RULE: If the unit has ANY transparent, glass, visor, dome, or see-through parts, those areas MUST be rendered in bright solid cyan (#00FFFF) in the prompt. Say "bright solid cyan (#00FFFF) transparent dome" not just "transparent dome". This cyan is detected and converted to real transparency in the 3D model
- Lead with art style: "dark sci-fi concept art illustration"
Return ONLY prompt text. Under 150 words. Include the magenta team-color areas naturally.""")

async def score_quality(key,img_path,fd,ud):
    r=await claude_with_image(key,f"""Evaluate this concept art for 3D model conversion.
Unit: {ud['name']} ({ud['role']}) from {fd['name']}
Expected: {ud['desc']}
Score 1-10. Respond ONLY with JSON:
{{"overall":<1-10>,"white_background":<1-10>,"full_body":<1-10>,"detail_clarity":<1-10>,"faction_accuracy":<1-10>,"unit_accuracy":<1-10>,"3d_convertibility":<1-10>,"verdict":"ACCEPT or REJECT","notes":"one sentence"}}""",img_path)
    try: return json.loads(r.replace("```json","").replace("```","").strip())
    except: return {"overall":5,"verdict":"ACCEPT","notes":f"Parse error: {r[:100]}"}

async def gen_concept_comfyui(url,prompt,neg,name,count=4,cfg_data=None,progress_key=None):
    slug=name.lower().replace(" ","_")
    cd=cfg_data or {}
    unet=cd.get("flux_unet","flux1-dev-fp8.safetensors")
    clip1=cd.get("flux_clip1","clip_l.safetensors")
    clip2=cd.get("flux_clip2","t5xxl_fp8_e4m3fn.safetensors")
    vae=cd.get("flux_vae","ae.safetensors")
    steps=cd.get("flux_steps",20)
    guidance=cd.get("flux_guidance",3.5)
    # FLUX workflow: UNETLoader + DualCLIPLoader + VAELoader
    wf={
        "10":{"class_type":"VAELoader","inputs":{"vae_name":vae}},
        "11":{"class_type":"DualCLIPLoader","inputs":{"clip_name1":clip1,"clip_name2":clip2,"type":"flux"}},
        "12":{"class_type":"UNETLoader","inputs":{"unet_name":unet,"weight_dtype":cd.get("flux_weight_dtype","default")}},
        "5":{"class_type":"EmptySD3LatentImage","inputs":{"width":1024,"height":1024,"batch_size":1}},
        "6":{"class_type":"CLIPTextEncode","inputs":{"text":prompt,"clip":["11",0]}},
        "7":{"class_type":"CLIPTextEncode","inputs":{"text":"","clip":["11",0]}},
        "3":{"class_type":"KSampler","inputs":{"seed":-1,"steps":steps,"cfg":guidance,"sampler_name":"euler","scheduler":"simple","denoise":1.0,"model":["12",0],"positive":["6",0],"negative":["7",0],"latent_image":["5",0]}},
        "8":{"class_type":"VAEDecode","inputs":{"samples":["3",0],"vae":["10",0]}},
        "9":{"class_type":"SaveImage","inputs":{"filename_prefix":f"rift_{slug}","images":["8",0]}}
    }
    imgs=[];errors=[]
    pk=progress_key or slug
    COMFY_PROGRESS[pk]={"current_image":0,"total_images":count,"step":0,"total_steps":steps,"status":"connecting","prompt_id":"","node":"","completed_images":0,"completed_files":[],"started_at":time.time(),"image_started_at":time.time(),"image_times":[]}

    # First check if ComfyUI is reachable
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r=await c.get(f"{url}/system_stats")
            if r.status_code!=200: errors.append(f"ComfyUI returned status {r.status_code}")
    except httpx.ConnectError: errors.append(f"Cannot connect to ComfyUI at {url} — is it running?");COMFY_PROGRESS.pop(pk,None);return imgs,errors
    except httpx.TimeoutException: errors.append(f"ComfyUI at {url} timed out on connectivity check");COMFY_PROGRESS.pop(pk,None);return imgs,errors
    except Exception as e: errors.append(f"ComfyUI connectivity check failed: {e}");COMFY_PROGRESS.pop(pk,None);return imgs,errors

    max_retries=3;retry_delay=15
    for i in range(count):
        COMFY_PROGRESS[pk].update({"current_image":i+1,"step":0,"status":"submitting","node":"","prompt_id":"","image_started_at":time.time()})
        w=json.loads(json.dumps(wf));w["3"]["inputs"]["seed"]=int(time.time()*1000)+i
        img_done=False
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=300) as c:
                    if attempt>0:
                        COMFY_PROGRESS[pk]["status"]="reconnecting"
                        COMFY_PROGRESS[pk]["node"]=f"retry {attempt+1}/{max_retries}"
                        log(f"ComfyUI image {i+1} retry {attempt+1}/{max_retries}")
                        await asyncio.sleep(retry_delay)
                    r=await c.post(f"{url}/prompt",json={"prompt":w});rd=r.json()
                    if "error" in rd:
                        err_detail=rd.get('error',{})
                        msg=err_detail.get('message','Unknown') if isinstance(err_detail,dict) else str(err_detail)
                        node_errs=rd.get('node_errors',{})
                        if node_errs:
                            for nid,ne in node_errs.items():
                                ne_errors=ne.get('errors',[]) if isinstance(ne,dict) else []
                                for e in ne_errors:
                                    em=e.get('message','') if isinstance(e,dict) else str(e)
                                    if em: msg+=f" | Node {nid}: {em}"
                        errors.append(f"ComfyUI error: {msg}")
                        COMFY_PROGRESS[pk]["status"]="error"
                        break  # validation errors won't fix on retry
                    if "node_errors" in rd and rd["node_errors"]:
                        details=[]
                        for nk,nv in rd["node_errors"].items():
                            ne_errors=nv.get('errors',[]) if isinstance(nv,dict) else []
                            for e in ne_errors:
                                em=e.get('message','') if isinstance(e,dict) else str(e)
                                details.append(f"node {nk}: {em}")
                        errs='; '.join(details) if details else str(rd["node_errors"])
                        errors.append(f"ComfyUI node errors: {errs}")
                        COMFY_PROGRESS[pk]["status"]="error"
                        break  # node errors won't fix on retry
                    pid=rd.get("prompt_id","")
                    if not pid: errors.append(f"ComfyUI returned no prompt_id: {json.dumps(rd)[:200]}");break
                    COMFY_PROGRESS[pk].update({"prompt_id":pid,"status":"queued"})
                    found=False;poll_failures=0
                    for _ in range(900):  # 900 × 2s = 30 min timeout per image
                        await asyncio.sleep(2)
                        try:
                            qr=await c.get(f"{url}/queue");qd=qr.json()
                            running=qd.get("queue_running",[])
                            for item in running:
                                if len(item)>=3 and item[1]==pid:
                                    COMFY_PROGRESS[pk]["status"]="generating"
                                    nodes_done=item[2] if len(item)>2 else {}
                                    if isinstance(nodes_done,dict):
                                        COMFY_PROGRESS[pk]["node"]=f"{len(nodes_done)} nodes done"
                            poll_failures=0
                        except: poll_failures+=1
                        try:
                            pr=await c.get(f"{url}/progress");pd_=pr.json()
                            if pd_.get("prompt_id")==pid:
                                COMFY_PROGRESS[pk]["step"]=pd_.get("value",0)
                                COMFY_PROGRESS[pk]["total_steps"]=pd_.get("max",steps)
                                COMFY_PROGRESS[pk]["status"]="generating"
                            poll_failures=0
                        except: poll_failures+=1
                        # If polling fails repeatedly, connection is probably dead
                        if poll_failures>=10: break
                        try:
                            h=await c.get(f"{url}/history/{pid}");hd=h.json()
                            if pid in hd:
                                out_data=hd[pid]
                                if out_data.get("status",{}).get("status_str")=="error":
                                    errors.append(f"ComfyUI execution error on image {i+1}")
                                    COMFY_PROGRESS[pk]["status"]="error"
                                for nid,out in out_data.get("outputs",{}).items():
                                    if "images" in out:
                                        for im in out["images"]:
                                            ir=await c.get(f"{url}/view",params={"filename":im["filename"],"subfolder":im.get("subfolder",""),"type":im.get("type","output")})
                                            fn=f"{slug}_{i}_{int(time.time())}.png";(CONCEPTS/fn).write_bytes(ir.content);imgs.append(fn)
                                COMFY_PROGRESS[pk]["completed_images"]=len(imgs)
                                COMFY_PROGRESS[pk]["completed_files"]=list(imgs)
                                COMFY_PROGRESS[pk]["step"]=steps
                                COMFY_PROGRESS[pk]["image_times"].append(time.time()-COMFY_PROGRESS[pk]["image_started_at"])
                                found=True;break
                            poll_failures=0
                        except: poll_failures+=1
                    if found: img_done=True;break
                    if poll_failures>=10:
                        log(f"ComfyUI connection lost during image {i+1}, will retry")
                        continue  # retry the image
                    errors.append(f"ComfyUI timed out waiting for image {i+1}");break
            except (httpx.ConnectError,httpx.TimeoutException) as e:
                log(f"ComfyUI gen {i} err: {e}")
                if attempt<max_retries-1: continue  # retry
                errors.append(f"ComfyUI gen {i+1}: {e} (after {max_retries} attempts)")
            except Exception as e: errors.append(f"ComfyUI gen {i+1}: {e}");log(f"ComfyUI gen {i} err: {e}");break
    COMFY_PROGRESS[pk]["status"]="done"
    COMFY_PROGRESS[pk]["completed_images"]=len(imgs)
    COMFY_PROGRESS[pk]["completed_files"]=list(imgs)
    return imgs,errors

async def gen_concept_bfl(api_key,prompt,name,count=4,cfg_data=None,progress_key=None):
    slug=name.lower().replace(" ","_")
    cd=cfg_data or {}
    model=cd.get("bfl_model","flux-dev")
    width=cd.get("bfl_width",1024);height=cd.get("bfl_height",1024)
    imgs=[];errors=[]
    pk=progress_key or slug
    COMFY_PROGRESS[pk]={"current_image":0,"total_images":count,"step":0,"total_steps":1,"status":"connecting","prompt_id":"","node":"","completed_images":0,"completed_files":[],"started_at":time.time(),"image_started_at":time.time(),"image_times":[]}
    headers={"x-key":api_key,"Content-Type":"application/json","accept":"application/json"}
    for i in range(count):
        COMFY_PROGRESS[pk].update({"current_image":i+1,"step":0,"status":"submitting","image_started_at":time.time()})
        try:
            async with httpx.AsyncClient(timeout=30) as c:
                r=await c.post(f"https://api.bfl.ai/v1/{model}",headers=headers,json={"prompt":prompt,"width":width,"height":height})
                if r.status_code==402: errors.append("BFL: out of credits");break
                if r.status_code==429: errors.append("BFL: rate limited, try again");break
                rd=r.json()
                task_id=rd.get("id","")
                polling_url=rd.get("polling_url","")
                if not task_id: errors.append(f"BFL returned no task id: {json.dumps(rd)[:200]}");continue
                COMFY_PROGRESS[pk].update({"prompt_id":task_id,"status":"generating","node":f"BFL {model}"})
            # Poll for completion
            for poll in range(300):  # 300 × 2s = 10 min timeout
                await asyncio.sleep(2)
                COMFY_PROGRESS[pk]["step"]=min(poll,COMFY_PROGRESS[pk]["total_steps"])
                try:
                    async with httpx.AsyncClient(timeout=15) as c:
                        poll_target=polling_url or f"https://api.bfl.ai/v1/get_result?id={task_id}"
                        pr=await c.get(poll_target,headers=headers)
                        pd_=pr.json()
                        status=pd_.get("status","")
                        if status=="Ready":
                            sample_url=pd_.get("result",{}).get("sample","")
                            if sample_url:
                                async with httpx.AsyncClient(timeout=60) as dl:
                                    ir=await dl.get(sample_url)
                                    fn=f"{slug}_{i}_{int(time.time())}.png";(CONCEPTS/fn).write_bytes(ir.content);imgs.append(fn)
                            COMFY_PROGRESS[pk]["completed_images"]=len(imgs)
                            COMFY_PROGRESS[pk]["completed_files"]=list(imgs)
                            COMFY_PROGRESS[pk]["step"]=1
                            COMFY_PROGRESS[pk]["image_times"].append(time.time()-COMFY_PROGRESS[pk]["image_started_at"])
                            break
                        elif status=="Content Moderated":
                            details=pd_.get("details",{})
                            reasons=details.get("Moderation Reasons",["unknown"]) if isinstance(details,dict) else ["unknown"]
                            errors.append(f"BFL content moderated image {i+1}: {', '.join(reasons)}");log(f"BFL moderated: {', '.join(reasons)}");break
                        elif status in("Error","Failed"):
                            errors.append(f"BFL generation failed for image {i+1}: {pd_.get('result','')}");break
                except Exception as e:
                    log(f"BFL poll error: {e}")
            else:
                errors.append(f"BFL timed out waiting for image {i+1}")
        except Exception as e: errors.append(f"BFL gen {i+1}: {e}");log(f"BFL gen {i} err: {e}")
    COMFY_PROGRESS[pk]["status"]="done"
    COMFY_PROGRESS[pk]["completed_images"]=len(imgs)
    COMFY_PROGRESS[pk]["completed_files"]=list(imgs)
    return imgs,errors

async def gen_3d_meshy(key,img_path):
    b64=base64.b64encode(img_path.read_bytes()).decode()
    async with httpx.AsyncClient(timeout=30) as c:
        r=await c.post("https://api.meshy.ai/openapi/v1/image-to-3d",headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},json={"image_url":f"data:image/png;base64,{b64}","enable_pbr":True,"should_remesh":True,"topology":"triangle","target_polycount":30000})
        return r.json()

async def poll_meshy(key,tid):
    async with httpx.AsyncClient(timeout=15) as c:
        r=await c.get(f"https://api.meshy.ai/openapi/v1/image-to-3d/{tid}",headers={"Authorization":f"Bearer {key}"})
        return r.json()

async def rig_meshy(key,model_url_or_task_id,height=1.7,is_task_id=False):
    body={"height_meters":height}
    if is_task_id: body["input_task_id"]=model_url_or_task_id
    else: body["model_url"]=model_url_or_task_id
    async with httpx.AsyncClient(timeout=30) as c:
        r=await c.post("https://api.meshy.ai/openapi/v1/rigging",headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},json=body)
        return r.json()

async def poll_meshy_rig(key,tid):
    async with httpx.AsyncClient(timeout=15) as c:
        r=await c.get(f"https://api.meshy.ai/openapi/v1/rigging/{tid}",headers={"Authorization":f"Bearer {key}"})
        return r.json()

async def animate_meshy(key,rig_task_id,action_id):
    async with httpx.AsyncClient(timeout=30) as c:
        r=await c.post("https://api.meshy.ai/openapi/v1/animations",headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},json={"rig_task_id":rig_task_id,"action_id":action_id})
        return r.json()

async def poll_meshy_anim(key,tid):
    async with httpx.AsyncClient(timeout=15) as c:
        r=await c.get(f"https://api.meshy.ai/openapi/v1/animations/{tid}",headers={"Authorization":f"Bearer {key}"})
        return r.json()

def blender_script(name,inp,outp,polys=15000):
    return f'''import bpy,os,sys,mathutils,math
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=r"{inp}")
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not meshes: print("No meshes");sys.exit(1)

# --- Ground plane / base removal ---
# Detect and remove meshes that are flat horizontal planes at the bottom (rocks, ground, bases)
if len(meshes)>1:
    all_z=[min(v.co.z for v in o.data.vertices) for o in meshes if o.data.vertices]
    global_min_z=min(all_z) if all_z else 0
    to_remove=[]
    for obj in meshes:
        if not obj.data.vertices: continue
        verts=obj.data.vertices
        zs=[v.co.z for v in verts]
        min_z,max_z=min(zs),max(zs)
        height=max_z-min_z
        # Get bounding box dimensions
        dims=obj.dimensions
        # A ground plane/rock base is: near the bottom, flat relative to its width, and smaller than the main unit
        is_bottom=(min_z<=global_min_z+0.01)
        is_flat=(height<max(dims.x,dims.y)*0.15) if max(dims.x,dims.y)>0 else False
        poly_count=len(obj.data.polygons)
        total_polys=sum(len(o.data.polygons) for o in meshes)
        is_minor=(poly_count<total_polys*0.3)
        if is_bottom and is_flat and is_minor:
            to_remove.append(obj)
            print(f"  Removing ground/base: {{obj.name}} ({{poly_count}} polys, height={{height:.3f}})")
    for obj in to_remove:
        meshes.remove(obj)
        bpy.data.objects.remove(obj,do_unlink=True)
    if to_remove: print(f"  Removed {{len(to_remove)}} ground/base objects")

for obj in meshes:
    bpy.context.view_layer.objects.active=obj;obj.select_set(True)

    # --- Transparency sentinel detection (cyan #00FFFF in texture) ---
    # Find the base color texture and create an alpha map from cyan regions
    for mi,mat in enumerate(obj.data.materials or []):
        if not mat or not mat.use_nodes: continue
        for node in mat.node_tree.nodes:
            if node.type=='BSDF_PRINCIPLED':
                bc=node.inputs.get("Base Color")
                alpha_input=node.inputs.get("Alpha")
                # Check for linked texture
                if bc and bc.is_linked:
                    tex_node=bc.links[0].from_node if bc.links else None
                    if tex_node and tex_node.type=='TEX_IMAGE' and tex_node.image:
                        img=tex_node.image
                        pixels=list(img.pixels)
                        w,h=img.size[0],img.size[1]
                        cyan_count=0;total=w*h
                        # Create alpha channel: scan for cyan sentinel pixels
                        # Cyan = high G, high B, low R
                        has_cyan=False
                        for py in range(h):
                            for px in range(w):
                                idx=(py*w+px)*4
                                r,g,b=pixels[idx],pixels[idx+1],pixels[idx+2]
                                if g>0.5 and b>0.5 and r<0.3 and (g+b-r)>1.0:
                                    cyan_count+=1
                        if cyan_count>50:  # at least 50 cyan pixels
                            has_cyan=True
                            print(f"  Cyan sentinel found: {{cyan_count}} pixels in {{mat.name}}")
                            # Create a copy of the texture with alpha channel based on cyan
                            alpha_img=img.copy()
                            alpha_img.name=f"{{img.name}}_alpha"
                            apx=list(alpha_img.pixels)
                            for py in range(h):
                                for px in range(w):
                                    idx=(py*w+px)*4
                                    r,g,b=apx[idx],apx[idx+1],apx[idx+2]
                                    if g>0.5 and b>0.5 and r<0.3 and (g+b-r)>1.0:
                                        apx[idx+3]=0.25  # set alpha to 25% for cyan areas
                                        # Also replace cyan with neutral gray for the visible color
                                        apx[idx]=0.6;apx[idx+1]=0.65;apx[idx+2]=0.7
                            alpha_img.pixels=apx
                            alpha_img.update()
                            # Replace texture node with alpha version
                            tex_node.image=alpha_img
                            # Enable alpha on material
                            mat.use_backface_culling=False
                            print(f"  Applied transparency to {{cyan_count}} pixels in {{mat.name}}")
                # Fallback: untextured materials with glass-like properties
                elif bc and not bc.is_linked:
                    c=bc.default_value;r,g,b=c[0],c[1],c[2]
                    brightness=(r+g+b)/3;saturation=max(r,g,b)-min(r,g,b)
                    rough=node.inputs.get("Roughness")
                    rough_val=rough.default_value if rough and not rough.is_linked else 0.5
                    if brightness>0.4 and saturation<0.15 and rough_val<0.3:
                        if alpha_input: alpha_input.default_value=0.3
                        mat.use_backface_culling=False
                        print(f"  Glass detected (color): {{mat.name}} -> alpha 0.3")

    # --- Standard optimization ---
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.001);bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    cp=len(obj.data.polygons)
    if cp>{polys}:
        m=obj.modifiers.new("Dec","DECIMATE");m.ratio=max({polys}/cp,0.1)
        bpy.ops.object.modifier_apply(modifier="Dec")
        print(f"  Decimated {{obj.name}}: {{cp}}->{{len(obj.data.polygons)}}")
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);obj.select_set(False)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS')
mx=max(d for o in meshes for d in o.dimensions)
if mx>0:
    sf=2.0/mx
    for o in meshes: o.scale*=sf
    bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=r"{outp}",export_format='GLB',use_selection=True,export_apply=True,export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6)
tp=sum(len(o.data.polygons) for o in meshes);fs=os.path.getsize(r"{outp}")/1024
print(f"Exported: {{tp}} polys, {{fs:.0f}}KB, TeamColor faces: {{tc_assigned}}")'''

def blender_animate_script(name,inp,outp,anim_type="float"):
    """Generate a Blender script for procedural animations — float/sway/pulse."""
    return f'''import bpy,math
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=r"{inp}")
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not meshes: print("No meshes");import sys;sys.exit(1)
# Set up animation
bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=120
bpy.context.scene.render.fps=30
for obj in meshes:
    bpy.context.view_layer.objects.active=obj
    # Floating bob animation
    for frame in range(1,121):
        bpy.context.scene.frame_set(frame)
        obj.location.z=math.sin(frame*0.08)*0.15
        obj.keyframe_insert(data_path="location",frame=frame)
        # Gentle rotation sway
        obj.rotation_euler.z=math.sin(frame*0.04)*0.08
        obj.rotation_euler.x=math.sin(frame*0.06+1.0)*0.03
        obj.keyframe_insert(data_path="rotation_euler",frame=frame)
        # Subtle pulsing scale
        s=1.0+math.sin(frame*0.12)*0.02
        obj.scale=(s,s,s)
        obj.keyframe_insert(data_path="scale",frame=frame)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=r"{outp}",export_format='GLB',use_selection=True,export_apply=False,export_animations=True)
print(f"Animated: {{len(meshes)}} objects, 120 frames")'''

async def run_blender_animate(bp,name,glb,anim_type="float"):
    slug=name.lower().replace(" ","_");outp=OPTIMIZED/f"{slug}_anim_{int(time.time())}.glb";sp=BLENDER_S/f"{slug}_anim.py"
    sp.write_text(blender_animate_script(name,str(glb),str(outp),anim_type))
    try:
        p=await asyncio.create_subprocess_exec(bp,"--background","--python",str(sp),stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
        so,se=await asyncio.wait_for(p.communicate(),timeout=120)
        return (outp.name,so.decode()+se.decode()) if outp.exists() else ("",so.decode()+se.decode())
    except FileNotFoundError: return "","Blender not found"
    except asyncio.TimeoutError: return "","Timeout"
    except Exception as e: return "",str(e)

async def run_blender(bp,name,glb):
    slug=name.lower().replace(" ","_");outp=OPTIMIZED/f"{slug}_opt_{int(time.time())}.glb";sp=BLENDER_S/f"{slug}.py"
    sp.write_text(blender_script(name,str(glb),str(outp)))
    try:
        p=await asyncio.create_subprocess_exec(bp,"--background","--python",str(sp),stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
        so,se=await asyncio.wait_for(p.communicate(),timeout=120)
        return (outp.name,so.decode()+se.decode()) if outp.exists() else ("",so.decode()+se.decode())
    except FileNotFoundError: return "","Blender not found"
    except asyncio.TimeoutError: return "","Timeout"
    except Exception as e: return "",str(e)

# ── Stage runner ──
async def run_stage(s,fk,un,stage):
    k=f"{fk}:{un}";us=s["units"][k];fd=FACTIONS[fk];ud=next(u for u in fd["units"] if u["name"]==un);cfg=s["config"]
    try:
        if stage=="prompt":
            us["status"]="working";save_state(s);log(f"[{un}] Generating prompt...")
            if not cfg.get("claude_key"): raise ValueError("Claude API key required")
            r=await refine_prompt(cfg["claude_key"],fd,ud)
            us["refined_prompt"]=r;us["prompt"]=r;us["status"]="review";us["error"]=""
            hist(us,"Prompt generated");log(f"[{un}] Prompt ready")

        elif stage=="concept":
            us["status"]="working";us["stage"]="concept";save_state(s);log(f"[{un}] Generating concepts...")
            p=us.get("refined_prompt") or us.get("prompt") or f"{fd['prefix']}, {ud['desc']}, isometric 3D game unit, white background, full body, 3/4 front view, sharp edges, even studio lighting, game-ready asset"
            pk=f"{fk}:{un}"
            backend=cfg.get("image_backend","comfyui")
            if backend=="bfl" and cfg.get("bfl_key"):
                log(f"[{un}] Using BFL API ({cfg.get('bfl_model','flux-dev')})")
                imgs,gen_errors=await gen_concept_bfl(cfg["bfl_key"],p,un,4,cfg_data=cfg,progress_key=pk)
            else:
                imgs,gen_errors=await gen_concept_comfyui(cfg.get("comfyui_url","http://127.0.0.1:8188"),p,fd["negative"],un,4,cfg_data=cfg,progress_key=pk)
            # Append new images to existing ones (preserve previous renders)
            existing=us.get("concept_images",[])
            us["concept_images"]=list(dict.fromkeys(existing+imgs));hist(us,f"{len(imgs)} concepts generated")
            if gen_errors:
                for e in gen_errors: hist(us,f"⚠ {e}");log(f"[{un}] {e}")
            if not imgs and gen_errors:
                us["error"]=gen_errors[0];us["status"]="error"
                hist(us,"Concept generation failed — check ComfyUI connection and config")
                save_state(s);return
            if cfg.get("claude_key") and imgs:
                log(f"[{un}] Scoring quality...");scores={}
                for im in imgs:
                    ip=CONCEPTS/im
                    if ip.exists(): scores[im]=await score_quality(cfg["claude_key"],ip,fd,ud)
                us["quality_scores"]=scores
                score_summary = ', '.join(str(v.get("overall","?"))+"/10" for v in scores.values())
                hist(us,f"Scored: {score_summary}")
                if us.get("_auto"):
                    th=cfg.get("auto_quality_threshold",7)
                    best=max(scores.items(),key=lambda x:x[1].get("overall",0)) if scores else (None,{"overall":0})
                    if best[0] and best[1].get("overall",0)>=th:
                        us["selected_concept"]=best[0];us["status"]="complete"
                        hist(us,f"Auto-approved: score {best[1]['overall']}/10")
                        log(f"[{un}] Auto-approved concept");us["stage"]="3d_model";us["status"]="queued";save_state(s)
                        await run_stage(s,fk,un,"3d_model");return
                    else: hist(us,f"Below threshold ({th}), manual review needed")
            us["status"]="review";us["error"]="";log(f"[{un}] Concepts ready")

        elif stage=="3d_model":
            us["status"]="working";us["stage"]="3d_model";save_state(s)
            cf=CONCEPTS/us["selected_concept"]
            if not cf.exists(): raise ValueError("Concept image not found")
            log(f"[{un}] Generating 3D model...")
            if not cfg.get("meshy_key"): raise ValueError("Meshy API key required")
            r=await gen_3d_meshy(cfg["meshy_key"],cf);tid=r.get("result") or r.get("task_id","")
            us["task_id"]=tid
            if not tid: raise ValueError(f"Meshy error: {json.dumps(r)}")
            mk=f"{fk}:{un}"
            COMFY_PROGRESS[mk]={"status":"generating","provider":"meshy","started_at":time.time(),"progress":0,"stage":"queued"}
            for _ in range(180):
                await asyncio.sleep(2);st=await poll_meshy(cfg["meshy_key"],tid)
                meshy_status=st.get("status","PENDING")
                meshy_progress=st.get("progress",0)
                COMFY_PROGRESS[mk].update({"progress":meshy_progress,"stage":meshy_status.lower(),"status":"generating"})
                if meshy_status=="SUCCEEDED":
                    mu=st.get("model_urls",{}).get("glb","");us["model_3d_url"]=mu
                    if mu:
                        async with httpx.AsyncClient(timeout=60) as c:
                            dl=await c.get(mu);fn=f"{un.lower().replace(' ','_')}_{int(time.time())}.glb";(MODELS3D/fn).write_bytes(dl.content);us["model_3d_path"]=fn
                    COMFY_PROGRESS[mk]["status"]="done";COMFY_PROGRESS[mk]["progress"]=100
                    hist(us,"3D model generated");log(f"[{un}] 3D model ready")
                    if us.get("_auto"):
                        us["status"]="complete";us["stage"]="rigging";us["status"]="queued";save_state(s)
                        await run_stage(s,fk,un,"rigging");return
                    us["status"]="review";us["error"]="";save_state(s);return
                elif meshy_status=="FAILED":
                    COMFY_PROGRESS[mk]["status"]="error"
                    raise ValueError(f"Meshy failed: {st.get('message','')}")
            COMFY_PROGRESS[mk]["status"]="error"
            raise ValueError("Meshy timed out")

        elif stage=="rigging":
            us["status"]="working";us["stage"]="rigging";save_state(s);log(f"[{un}] Rigging/optimizing...")
            mp=MODELS3D/us.get("model_3d_path","")
            slug=un.lower().replace(" ","_")
            mk=f"{fk}:{un}"
            # Step 1: Blender optimization (decimation, team color, normalization)
            if mp.exists() and cfg.get("blender_path"):
                on,ol=await run_blender(cfg["blender_path"],un,mp)
                if on: us["optimized_path"]=on;hist(us,f"Blender optimized: {on}");log(f"[{un}] Optimized")
                else: hist(us,f"Blender skipped: {ol[:100]}")
            # Step 2: Meshy auto-rig + animation (if key available)
            rig_model=us.get("optimized_path") or us.get("model_3d_path","")
            rig_file=OPTIMIZED/rig_model if (OPTIMIZED/rig_model).exists() else MODELS3D/rig_model if rig_model else None
            if cfg.get("meshy_key") and rig_file and rig_file.exists():
                log(f"[{un}] Sending to Meshy for rigging...")
                COMFY_PROGRESS[mk]={"status":"generating","provider":"meshy","started_at":time.time(),"progress":0,"stage":"rigging"}
                try:
                    # Use task_id if available, otherwise upload GLB as base64 data URI
                    rig_tid_from_3d=us.get("task_id","")
                    if rig_tid_from_3d:
                        rr=await rig_meshy(cfg["meshy_key"],rig_tid_from_3d,is_task_id=True)
                    else:
                        b64=base64.b64encode(rig_file.read_bytes()).decode()
                        data_uri=f"data:model/gltf-binary;base64,{b64}"
                        rr=await rig_meshy(cfg["meshy_key"],data_uri,is_task_id=False)
                    rig_tid=rr.get("result","")
                    if rig_tid:
                        us["rig_task_id"]=rig_tid
                        for _ in range(180):
                            await asyncio.sleep(2);rst=await poll_meshy_rig(cfg["meshy_key"],rig_tid)
                            rig_status=rst.get("status","PENDING")
                            COMFY_PROGRESS[mk].update({"progress":rst.get("progress",0),"stage":f"rig:{rig_status.lower()}"})
                            if rig_status=="SUCCEEDED":
                                result=rst.get("result",{}) or {}
                                # Download rigged GLB — check both top-level and result nested
                                rigged_url=result.get("rigged_character_glb_url","") or rst.get("rigged_character_glb_url","")
                                if rigged_url:
                                    async with httpx.AsyncClient(timeout=60) as c:
                                        dl=await c.get(rigged_url)
                                        fn=f"{slug}_rigged_{int(time.time())}.glb";(OPTIMIZED/fn).write_bytes(dl.content)
                                        us["rigged_path"]=fn;hist(us,f"Meshy rigged: {fn}");log(f"[{un}] Rigged")
                                else: log(f"[{un}] Meshy rig succeeded but no GLB URL in response")
                                # Download walk/run animations — handle both response formats
                                anims=result.get("basic_animations",{}) or rst.get("basic_animations",{}) or {}
                                anim_paths={}
                                for anim_name in["walking","running"]:
                                    # Try multiple URL key formats
                                    anim_url=anims.get(f"{anim_name}_glb_url","")
                                    if not anim_url:
                                        anim_data=anims.get(anim_name,{})
                                        if isinstance(anim_data,dict):
                                            anim_url=anim_data.get("glb_with_skin","") or anim_data.get("glb_url","")
                                        elif isinstance(anim_data,str): anim_url=anim_data
                                    if anim_url:
                                        async with httpx.AsyncClient(timeout=60) as c:
                                            dl=await c.get(anim_url)
                                            afn=f"{slug}_{anim_name}_{int(time.time())}.glb";(OPTIMIZED/afn).write_bytes(dl.content)
                                            anim_paths[anim_name]=afn
                                if anim_paths:
                                    us["animations"]=anim_paths;hist(us,f"Animations: {', '.join(anim_paths.keys())}")
                                    log(f"[{un}] Animations downloaded: {', '.join(anim_paths.keys())}")
                                else: log(f"[{un}] Meshy rig succeeded but no animations in response")
                                COMFY_PROGRESS[mk]["status"]="done";break
                            elif rig_status=="FAILED":
                                hist(us,f"Meshy rigging failed: {rst.get('message','')}");log(f"[{un}] Rig failed")
                                COMFY_PROGRESS[mk]["status"]="error";break
                    else: hist(us,f"Meshy rig returned no task id")
                except Exception as e: hist(us,f"Meshy rig error: {str(e)[:100]}");log(f"[{un}] Rig error: {e}")
            # Step 3: Blender procedural animation fallback (if no Meshy animations)
            if not us.get("animations") and cfg.get("blender_path"):
                anim_source=OPTIMIZED/us.get("rigged_path","") if us.get("rigged_path") and (OPTIMIZED/us["rigged_path"]).exists() else OPTIMIZED/us.get("optimized_path","") if us.get("optimized_path") and (OPTIMIZED/us["optimized_path"]).exists() else mp
                if anim_source and anim_source.exists():
                    log(f"[{un}] Generating procedural animation via Blender...")
                    afn,alog=await run_blender_animate(cfg["blender_path"],un,anim_source)
                    if afn:
                        us.setdefault("animations",{})["idle_float"]=afn
                        hist(us,f"Procedural animation: {afn}");log(f"[{un}] Procedural animation ready")
                    else: hist(us,f"Procedural animation failed: {alog[:100]}")
            us["rigged_path"]=us.get("rigged_path") or us.get("optimized_path") or us.get("model_3d_path","")
            if us.get("_auto"):
                us["status"]="complete";us["stage"]="export";us["status"]="queued";save_state(s)
                await run_stage(s,fk,un,"export");return
            us["status"]="review";us["error"]=""

        elif stage=="export":
            us["status"]="complete";us["stage"]="export"
            f=us.get("optimized_path") or us.get("rigged_path") or us.get("model_3d_path","")
            us["exported_path"]=f
            src=OPTIMIZED/f if(OPTIMIZED/f).exists() else MODELS3D/f
            if src.exists(): shutil.copy2(src,OUTPUTS/f)
            hist(us,"Pipeline complete!");log(f"[{un}] COMPLETE");slog(s,f"{un} complete")

    except Exception as e:
        us["error"]=str(e);us["status"]="error";hist(us,f"Error: {e}");log(f"[{un}] ERROR: {e}")
    save_state(s)

# ── Batch ──
async def run_batch(s,fk,units,auto,bid):
    sem=asyncio.Semaphore(s["config"].get("batch_parallel",2))
    async def proc(un):
        async with sem:
            us=get_us(s,fk,un);us["_auto"]=auto;slog(s,f"Batch: {un}")
            for st in STAGES:
                if us["stage"]=="export" and us["status"]=="complete": break
                if STAGES.index(st)<STAGES.index(us["stage"]) and us["status"] in("complete","review"): continue
                us["stage"]=st;us["status"]="queued";save_state(s)
                await run_stage(s,fk,un,st)
                if not auto and us["status"]=="review": slog(s,f"Batch: {un} paused at {st}");break
                if us["status"]=="error": slog(s,f"Batch: {un} failed at {st}");break
            us.pop("_auto",None);save_state(s)
    await asyncio.gather(*[proc(u) for u in units],return_exceptions=True)
    s["batch_jobs"][bid]["status"]="complete";s["batch_jobs"][bid]["done"]=time.strftime("%H:%M:%S")
    slog(s,f"Batch {bid} done");save_state(s)

# ── Pydantic models ──
class ConfigUpdate(BaseModel):
    claude_key:Optional[str]=None;meshy_key:Optional[str]=None;tripo_key:Optional[str]=None
    comfyui_url:Optional[str]=None;blender_path:Optional[str]=None
    auto_quality_threshold:Optional[int]=None;batch_parallel:Optional[int]=None
    flux_unet:Optional[str]=None;flux_clip1:Optional[str]=None;flux_clip2:Optional[str]=None
    flux_vae:Optional[str]=None;flux_steps:Optional[int]=None;flux_guidance:Optional[float]=None;flux_weight_dtype:Optional[str]=None
    image_backend:Optional[str]=None;bfl_key:Optional[str]=None;bfl_model:Optional[str]=None;bfl_width:Optional[int]=None;bfl_height:Optional[int]=None
class ApproveReq(BaseModel):
    faction:str;unit:str;selection:Optional[str]=None
class PromptEdit(BaseModel):
    faction:str;unit:str;prompt:str
class BatchReq(BaseModel):
    faction:str;units:Optional[List[str]]=None;auto_approve:Optional[bool]=False

# ── FastAPI ──
@asynccontextmanager
async def lifespan(a):
    # Recover units stuck in "working" from a previous server crash
    s=load_state();recovered=[]
    for k,us in s.get("units",{}).items():
        if us.get("status")=="working":
            # If the stage output file already exists, mark as review instead of error
            stage=us.get("stage","")
            if stage=="3d_model" and us.get("model_3d_path") and (MODELS3D/us["model_3d_path"]).exists():
                us["status"]="review";us["error"]=""
                hist(us,"Recovered: 3D model file found, marking for review");recovered.append(k);continue
            if stage=="rigging" and us.get("optimized_path") and (OPTIMIZED/us["optimized_path"]).exists():
                us["status"]="review";us["error"]=""
                hist(us,"Recovered: optimized model found, marking for review");recovered.append(k);continue
            us["status"]="error";us["error"]="Server restarted while generating — please retry"
            hist(us,"Recovered from stuck 'working' state");recovered.append(k)
    if recovered:
        save_state(s);log(f"Recovered {len(recovered)} stuck units: {', '.join(recovered)}")
    yield
app=FastAPI(title="RIFT Pipeline v2",lifespan=lifespan)
app.mount("/static",StaticFiles(directory=str(BASE/"static")),name="static")
app.mount("/concepts",StaticFiles(directory=str(CONCEPTS)),name="concepts")
app.mount("/models3d",StaticFiles(directory=str(MODELS3D)),name="models3d")
app.mount("/optimized",StaticFiles(directory=str(OPTIMIZED)),name="optimized")
app.mount("/outputs_dl",StaticFiles(directory=str(OUTPUTS)),name="outputs_dl")

@app.get("/")
async def root(): return FileResponse(BASE/"static"/"index.html")

class FactionUpdate(BaseModel):
    style_guide:Optional[str]=None
    prefix:Optional[str]=None
    negative:Optional[str]=None
    team_color_areas:Optional[str]=None
    team_color_prompt_hint:Optional[str]=None
    team_color_sentinel:Optional[str]=None

class UnitDescsUpdate(BaseModel):
    descs:dict  # {index: description}

@app.get("/api/factions")
async def api_factions(): return FACTIONS

@app.post("/api/reload-factions")
async def api_reload_factions():
    global FACTIONS
    if FACTIONS_FILE.exists(): FACTIONS=json.loads(FACTIONS_FILE.read_text())
    return{"ok":True}

@app.post("/api/faction/{fk}/units")
async def api_update_unit_descs(fk:str,r:UnitDescsUpdate):
    if fk not in FACTIONS: raise HTTPException(404,"Faction not found")
    fd=FACTIONS[fk]
    for idx_str,desc in r.descs.items():
        idx=int(idx_str)
        if 0<=idx<len(fd["units"]): fd["units"][idx]["desc"]=desc
    FACTIONS_FILE.write_text(json.dumps(FACTIONS,indent=2))
    return{"ok":True}

@app.post("/api/faction/{fk}")
async def api_update_faction(fk:str,r:FactionUpdate):
    if fk not in FACTIONS: raise HTTPException(404,"Faction not found")
    fd=FACTIONS[fk]
    if r.style_guide is not None: fd["style_guide"]=r.style_guide
    if r.prefix is not None: fd["prefix"]=r.prefix
    if r.negative is not None: fd["negative"]=r.negative
    tc=fd.setdefault("team_color",{"sentinel":"#FF00FF","areas":"","prompt_hint":""})
    if r.team_color_areas is not None: tc["areas"]=r.team_color_areas
    if r.team_color_prompt_hint is not None: tc["prompt_hint"]=r.team_color_prompt_hint
    if r.team_color_sentinel is not None: tc["sentinel"]=r.team_color_sentinel
    FACTIONS_FILE.write_text(json.dumps(FACTIONS,indent=2))
    return{"ok":True}

@app.get("/api/state")
async def api_state(): return load_state()

@app.post("/api/config")
async def api_config(c:ConfigUpdate):
    s=load_state()
    for k,v in c.model_dump(exclude_none=True).items(): s["config"][k]=v
    save_state(s);return{"ok":True}

@app.post("/api/generate-prompt")
async def api_gen_prompt(r:ApproveReq):
    s=load_state();get_us(s,r.faction,r.unit);save_state(s)
    _safe_task(run_stage(s,r.faction,r.unit,"prompt"),s,r.faction,r.unit);return{"ok":True}

@app.post("/api/regenerate-all-prompts/{fk}")
async def api_regen_all_prompts(fk:str):
    if fk not in FACTIONS: raise HTTPException(404,"Faction not found")
    s=load_state();cfg=s["config"]
    if not cfg.get("claude_key"): raise HTTPException(400,"Need Claude key")
    fd=FACTIONS[fk];count=0
    for ud in fd["units"]:
        us=get_us(s,fk,ud["name"])
        us["status"]="working";save_state(s)
        _safe_task(run_stage(s,fk,ud["name"],"prompt"),s,fk,ud["name"])
        count+=1
    return{"ok":True,"count":count}

@app.post("/api/edit-prompt")
async def api_edit(r:PromptEdit):
    s=load_state();us=get_us(s,r.faction,r.unit);us["refined_prompt"]=r.prompt;us["prompt"]=r.prompt;us["status"]="review"
    save_state(s);return{"ok":True}

@app.post("/api/approve")
async def api_approve(r:ApproveReq):
    s=load_state();us=get_us(s,r.faction,r.unit);cur=us["stage"];idx=STAGES.index(cur)
    if cur=="concept" and r.selection: us["selected_concept"]=r.selection
    us["status"]="complete";hist(us,f"Approved: {cur}");save_state(s)
    if idx<len(STAGES)-1:
        nxt=STAGES[idx+1];us["stage"]=nxt;us["status"]="queued";save_state(s)
        _safe_task(run_stage(s,r.faction,r.unit,nxt),s,r.faction,r.unit);return{"next":nxt}
    return{"next":"done"}

@app.post("/api/reject")
async def api_reject(r:ApproveReq):
    s=load_state();us=get_us(s,r.faction,r.unit);us["status"]="queued";us["error"]=""
    hist(us,f"Rejected: {us['stage']}");save_state(s)
    _safe_task(run_stage(s,r.faction,r.unit,us["stage"]),s,r.faction,r.unit);return{"ok":True}

@app.post("/api/retry")
async def api_retry(r:ApproveReq):
    s=load_state();us=get_us(s,r.faction,r.unit);us["status"]="queued";us["error"]="";save_state(s)
    _safe_task(run_stage(s,r.faction,r.unit,us["stage"]),s,r.faction,r.unit);return{"ok":True}

class ResetReq(BaseModel):
    faction:str;unit:str;target_stage:str

@app.post("/api/reset-stage")
async def api_reset_stage(r:ResetReq):
    if r.target_stage not in STAGES: raise HTTPException(400,"Invalid stage")
    s=load_state();us=get_us(s,r.faction,r.unit)
    ti=STAGES.index(r.target_stage)
    # Clear data from target stage onward
    if ti<=0: us["refined_prompt"]="";us["prompt"]=""
    if ti<=1: us["concept_images"]=[];us["selected_concept"]="";us["quality_scores"]={}
    if ti<=2: us["model_3d_url"]="";us["model_3d_path"]="";us["task_id"]=""
    if ti<=3: us["optimized_path"]="";us["rigged_path"]=""
    if ti<=4: us["exported_path"]=""
    us["stage"]=r.target_stage;us["status"]="idle";us["error"]=""
    hist(us,f"Reset to {r.target_stage}");save_state(s);return{"ok":True}

@app.get("/api/model-materials/{fk}/{un}")
async def api_model_materials(fk:str,un:str):
    """List materials in a unit's 3D model by running Blender to inspect it."""
    s=load_state();us=get_us(s,fk,un);cfg=s["config"]
    mp=us.get("model_3d_path","")
    model_file=OPTIMIZED/us.get("optimized_path","") if us.get("optimized_path") and (OPTIMIZED/us["optimized_path"]).exists() else MODELS3D/mp if mp else None
    if not model_file or not model_file.exists(): raise HTTPException(404,"No model file")
    bp=cfg.get("blender_path","blender")
    script=f'''import bpy,json
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=r"{model_file}")
mats=[]
seen=set()
for obj in bpy.context.scene.objects:
    if obj.type!='MESH': continue
    for mat in (obj.data.materials or []):
        if not mat or mat.name in seen: continue
        seen.add(mat.name)
        info={{"name":mat.name,"alpha":1.0}}
        for node in mat.node_tree.nodes:
            if node.type=='BSDF_PRINCIPLED':
                a=node.inputs.get("Alpha")
                if a: info["alpha"]=round(a.default_value,2)
        mats.append(info)
print("MATERIALS_JSON:"+json.dumps(mats))
'''
    sp=BLENDER_S/"inspect_mats.py";sp.write_text(script)
    try:
        p=await asyncio.create_subprocess_exec(bp,"--background","--python",str(sp),stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
        so,se=await asyncio.wait_for(p.communicate(),timeout=30)
        out=so.decode()
        for line in out.split("\n"):
            if line.startswith("MATERIALS_JSON:"):
                return json.loads(line.replace("MATERIALS_JSON:",""))
        return[]
    except: return[]

class TransparencyReq(BaseModel):
    faction:str;unit:str;materials:dict  # {material_name: alpha_value}

@app.post("/api/apply-transparency")
async def api_apply_transparency(r:TransparencyReq):
    """Apply transparency to specific materials in a unit's model via Blender."""
    s=load_state();us=get_us(s,r.faction,r.unit);cfg=s["config"]
    mp=us.get("optimized_path") or us.get("model_3d_path","")
    model_file=OPTIMIZED/mp if (OPTIMIZED/mp).exists() else MODELS3D/mp
    if not model_file.exists(): raise HTTPException(404,"No model file")
    bp=cfg.get("blender_path","blender")
    slug=r.unit.lower().replace(" ","_")
    outp=OPTIMIZED/f"{slug}_transparent_{int(time.time())}.glb"
    mat_json=json.dumps(r.materials)
    script=f'''import bpy,json
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=r"{model_file}")
alphas=json.loads('{mat_json}')
for obj in bpy.context.scene.objects:
    if obj.type!='MESH': continue
    for mat in (obj.data.materials or []):
        if not mat or mat.name not in alphas: continue
        for node in mat.node_tree.nodes:
            if node.type=='BSDF_PRINCIPLED':
                a=node.inputs.get("Alpha")
                if a: a.default_value=alphas[mat.name]
                mat.use_backface_culling=False
                print(f"Set {{mat.name}} alpha={{alphas[mat.name]}}")
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=r"{outp}",export_format='GLB',use_selection=True,export_apply=True)
print("DONE")
'''
    sp=BLENDER_S/f"{slug}_transparency.py";sp.write_text(script)
    try:
        p=await asyncio.create_subprocess_exec(bp,"--background","--python",str(sp),stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
        so,se=await asyncio.wait_for(p.communicate(),timeout=60)
        if outp.exists():
            us["optimized_path"]=outp.name;save_state(s)
            return{{"ok":True,"path":outp.name}}
        return{{"ok":False,"error":so.decode()[:200]}}
    except Exception as e: return{{"ok":False,"error":str(e)}}

@app.post("/api/score-concept")
async def api_score(r:ApproveReq):
    s=load_state();us=get_us(s,r.faction,r.unit);cfg=s["config"];fd=FACTIONS[r.faction];ud=next(u for u in fd["units"] if u["name"]==r.unit)
    if not cfg.get("claude_key"): raise HTTPException(400,"Need Claude key")
    scores={}
    for im in us.get("concept_images",[]):
        ip=CONCEPTS/im
        if ip.exists(): scores[im]=await score_quality(cfg["claude_key"],ip,fd,ud)
    us["quality_scores"]=scores;save_state(s);return{"scores":scores}

@app.post("/api/batch")
async def api_batch(r:BatchReq):
    s=load_state();fd=FACTIONS.get(r.faction)
    if not fd: raise HTTPException(404,"Faction not found")
    units=r.units or[u["name"] for u in fd["units"]]
    bid=f"b_{int(time.time())}";s["batch_jobs"][bid]={"faction":r.faction,"units":units,"auto":r.auto_approve,"status":"running","started":time.strftime("%H:%M:%S")}
    slog(s,f"Batch {bid}: {len(units)} units, auto={r.auto_approve}");save_state(s)
    asyncio.create_task(run_batch(s,r.faction,units,r.auto_approve,bid));return{"batch_id":bid,"count":len(units)}

@app.get("/api/batch/{bid}")
async def api_batch_status(bid:str):
    s=load_state();return s.get("batch_jobs",{}).get(bid,{"status":"not_found"})

@app.get("/api/log")
async def api_log():
    s=load_state();return s.get("log",[])

@app.post("/api/upload-concept/{fk}/{un}")
async def api_upload(fk:str,un:str,file:UploadFile=File(...)):
    fn=f"{un.lower().replace(' ','_')}_up_{int(time.time())}.png";(CONCEPTS/fn).write_bytes(await file.read())
    s=load_state();us=get_us(s,fk,un);us["concept_images"].append(fn);us["stage"]="concept";us["status"]="review"
    save_state(s);return{"fn":fn}

@app.get("/api/concept-images/{fk}/{un}")
async def api_concept_images(fk:str,un:str):
    """Scan concepts/ folder for all images matching this unit, regardless of state."""
    slug=un.lower().replace(" ","_")
    prefix=f"rift_{slug}_"
    # Also include uploaded images and any state-tracked images
    disk_files=sorted([f.name for f in CONCEPTS.iterdir() if f.is_file() and f.suffix.lower() in ('.png','.jpg','.jpeg','.webp') and (f.name.startswith(prefix) or f.name.startswith(f"{slug}_"))], key=lambda n:(CONCEPTS/n).stat().st_mtime)
    # Merge with state-tracked images (in case naming doesn't match)
    s=load_state();us=get_us(s,fk,un)
    state_imgs=us.get("concept_images",[])
    all_imgs=list(dict.fromkeys(disk_files+[i for i in state_imgs if (CONCEPTS/i).exists()]))
    return {"images":all_imgs}

@app.delete("/api/concept-image/{fk}/{un}/{filename}")
async def api_delete_concept(fk:str,un:str,filename:str):
    """Delete a single concept image from disk and state."""
    fp=CONCEPTS/filename
    if not fp.exists(): raise HTTPException(404,"Image not found")
    # Safety: ensure the file is actually in the concepts directory
    if fp.resolve().parent!=CONCEPTS.resolve(): raise HTTPException(400,"Invalid path")
    fp.unlink()
    s=load_state();us=get_us(s,fk,un)
    if filename in us.get("concept_images",[]): us["concept_images"].remove(filename)
    if us.get("selected_concept")==filename: us["selected_concept"]=""
    us.get("quality_scores",{}).pop(filename,None)
    hist(us,f"Deleted concept image: {filename}")
    save_state(s);return{"ok":True}

@app.get("/api/unit/{fk}/{un}")
async def api_unit(fk:str,un:str):
    s=load_state();return{"state":get_us(s,fk,un),"unit":next((u for u in FACTIONS.get(fk,{}).get("units",[]) if u["name"]==un),{}),"faction":FACTIONS.get(fk,{})}

@app.get("/api/comfyui-progress/{fk}/{un}")
async def api_comfyui_progress(fk:str,un:str):
    pk=f"{fk}:{un}"
    return COMFY_PROGRESS.get(pk,{"status":"idle"})

@app.get("/api/comfyui-models")
async def api_comfyui_models():
    """Query ComfyUI for available model files."""
    cfg=load_state()["config"];url=cfg.get("comfyui_url","http://127.0.0.1:8188")
    results={}
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            for folder in ["unet","clip","vae","checkpoints"]:
                try:
                    r=await c.get(f"{url}/models/{folder}")
                    if r.status_code==200: results[folder]=r.json()
                except: results[folder]=[]
            # Also try object_info for available node types
            try:
                r=await c.get(f"{url}/object_info/UNETLoader")
                if r.status_code==200:
                    info=r.json()
                    unet_names=info.get("UNETLoader",{}).get("input",{}).get("required",{}).get("unet_name",[[]])[0]
                    results["unet_names"]=unet_names
            except: pass
            try:
                r=await c.get(f"{url}/object_info/DualCLIPLoader")
                if r.status_code==200:
                    info=r.json()
                    clip_names=info.get("DualCLIPLoader",{}).get("input",{}).get("required",{}).get("clip_name1",[[]])[0]
                    results["clip_names"]=clip_names
            except: pass
            try:
                r=await c.get(f"{url}/object_info/VAELoader")
                if r.status_code==200:
                    info=r.json()
                    vae_names=info.get("VAELoader",{}).get("input",{}).get("required",{}).get("vae_name",[[]])[0]
                    results["vae_names"]=vae_names
            except: pass
    except Exception as e: return{"error":str(e)}
    return results

@app.get("/api/blender-script/{fk}/{un}")
async def api_blender(fk:str,un:str):
    s=load_state();us=get_us(s,fk,un);mp=us.get("model_3d_path","")
    if not mp: raise HTTPException(404,"No model")
    return{"script":blender_script(un,str(MODELS3D/mp),str(OPTIMIZED/f"{un.lower().replace(' ','_')}_opt.glb"))}

if __name__=="__main__":
    import uvicorn;uvicorn.run(app,host="0.0.0.0",port=8000)
