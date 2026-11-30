
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import * as SkeletonUtils from "three/addons/utils/SkeletonUtils.js";

let scene, camera, renderer, avatar;
let avatarMixer = null;
let workoutAction = null;
let squatSourcePromise = null;
let workoutElapsed = 0;
let animationFrame;
let currentStyle = "realistic";
let currentGender = "female";
let currentWorkout = "squats";
let isRunning = false;
let phase = 0;
let repetitions = 0;
let targetReps = 10;
let lastCycle = 0;
let lastTime = 0;
let workoutStartedAt = null;
let workoutSaved = false;
let savingWorkout = false;

const container = document.getElementById("fitness3d");

if (container) {
    initFitnessStudio();
}

function initFitnessStudio() {
    scene = new THREE.Scene();
    scene.background = new THREE.Color("#071510");
    scene.fog = new THREE.Fog("#071510", 12, 35);

    camera = new THREE.PerspectiveCamera(
        45,
        container.clientWidth / container.clientHeight,
        0.1,
        100
    );

    camera.position.set(0, 2.5, 8);
    camera.lookAt(0, 1.3, 0);

    renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;

    container.appendChild(renderer.domElement);

    scene.add(new THREE.HemisphereLight("#ffffff", "#163b2a", 2));

    const light = new THREE.DirectionalLight("#b8ffd2", 3);
    light.position.set(4, 8, 5);
    light.castShadow = true;
    scene.add(light);

    createGym();
    createAvatar(currentStyle);

    window.addEventListener("resize", resizeScene);
    animate();
}

function createGym() {
    const floor = new THREE.Mesh(
        new THREE.PlaneGeometry(30, 30),
        new THREE.MeshStandardMaterial({ color: "#10271d" })
    );

    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -0.05;
    floor.receiveShadow = true;
    scene.add(floor);

    scene.add(new THREE.GridHelper(30, 30, "#1e9b65", "#173c2c"));

    const ring = new THREE.Mesh(
        new THREE.TorusGeometry(2.3, 0.025, 12, 100),
        new THREE.MeshBasicMaterial({ color: "#29e68a" })
    );

    ring.rotation.x = Math.PI / 2;
    ring.position.y = 0.02;
    scene.add(ring);

    const wall = new THREE.Mesh(
        new THREE.BoxGeometry(14, 7, 0.3),
        new THREE.MeshStandardMaterial({ color: "#0b1d14" })
    );

    wall.position.set(0, 3.4, -5);
    scene.add(wall);
}


function createAvatar(style, gender = currentGender) {
    if (avatarMixer) avatarMixer.stopAllAction();
    if (avatar) scene.remove(avatar);
    avatarMixer = null;
    workoutAction = null;

    currentGender = gender;
    avatar = new THREE.Group();

    const female = gender === "female";

    if (female || gender === "male") {
        const loadingAvatar = avatar;
        const modelGender = gender;
        loadingAvatar.userData = {};
        scene.add(loadingAvatar);

        const loader = new GLTFLoader();
        loader.load(
            female ? "/static/models/female.glb" : "/static/models/male.glb",
            (gltf) => {
                if (avatar !== loadingAvatar || currentGender !== modelGender) return;

                gltf.scene.traverse((object) => {
                    if (object.isMesh) {
                        object.castShadow = true;
                        object.receiveShadow = true;
                    }
                });

                const bounds = new THREE.Box3().setFromObject(gltf.scene);
                const size = bounds.getSize(new THREE.Vector3());
                const center = bounds.getCenter(new THREE.Vector3());
                const height = Math.max(size.y, 0.001);
                gltf.scene.scale.setScalar(2.75 / height);
                gltf.scene.position.set(-center.x * (2.75 / height), -bounds.min.y * (2.75 / height), -center.z * (2.75 / height));

                loadingAvatar.add(gltf.scene);
                loadingAvatar.userData.model = gltf.scene;

                // Capture the original Mixamo bone positions before
                // applying any built-in animation.
                avatarMixer = null;

                const bones = getWorkoutBones();
                const foundBones = bones
                    ? Object.values(bones).filter(Boolean).length
                    : 0;

                const status = document.getElementById("workoutStatus");

                if (status) {
                    status.textContent = foundBones
                        ? `Avatar ready! ${foundBones} skeleton controls connected.`
                        : "Avatar loaded, but skeleton controls were not found.";
                }

                console.log("DAYORA skeleton controls connected:", foundBones);
                setupSquatAnimation(gltf.scene, loadingAvatar);
            },
            undefined,
            (error) => {
                console.error(`Could not load ${modelGender} avatar:`, error);
                document.getElementById("workoutStatus").textContent =
                    `Could not load the ${modelGender} avatar model.`;
            }
        );
        return;
    }

    const skin = new THREE.MeshStandardMaterial({
        color: style === "realistic" ? "#b87959" : "#e6a77e",
        roughness: 0.75
    });

    const clothes = new THREE.MeshStandardMaterial({
        color: female ? "#20b879" : "#2879c7",
        roughness: 0.65
    });

    const hair = new THREE.MeshStandardMaterial({
        color: female ? "#24160f" : "#30251f",
        roughness: 0.9
    });

    const shoes = new THREE.MeshStandardMaterial({
        color: "#17231e",
        roughness: 0.8
    });

    function addPart(geometry, material, x, y, z, scale = null) {
        const mesh = new THREE.Mesh(geometry, material);
        mesh.position.set(x, y, z);
        if (scale) mesh.scale.set(...scale);
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        avatar.add(mesh);
        return mesh;
    }

    function addLimb(radius, length, material, x, y, z, foot = false) {
        const group = new THREE.Group();

        const bone = new THREE.Mesh(
            new THREE.CylinderGeometry(radius * 0.78, radius, length, 24),
            material
        );
        bone.castShadow = true;
        group.add(bone);

        const jointTop = new THREE.Mesh(
            new THREE.SphereGeometry(radius, 20, 16),
            material
        );
        jointTop.position.y = length / 2;
        group.add(jointTop);

        const jointBottom = new THREE.Mesh(
            new THREE.SphereGeometry(radius, 20, 16),
            material
        );
        jointBottom.position.y = -length / 2;
        group.add(jointBottom);

        const handOrFoot = new THREE.Mesh(
            new THREE.SphereGeometry(foot ? 0.14 : 0.105, 20, 16),
            foot ? shoes : skin
        );

        handOrFoot.position.set(
            0,
            -length / 2 - 0.09,
            foot ? 0.10 : 0
        );

        handOrFoot.scale.set(
            foot ? 1.15 : 1,
            foot ? 0.65 : 1,
            foot ? 1.7 : 1
        );

        group.add(handOrFoot);
        group.position.set(x, y, z);
        group.traverse(obj => {
            if (obj.isMesh) obj.castShadow = true;
        });

        avatar.add(group);
        return group;
    }

    // Torso and waist
    const body = addPart(
        new THREE.SphereGeometry(1, 32, 32),
        clothes,
        0, 1.55, 0,
        female ? [0.36, 0.62, 0.23] : [0.43, 0.63, 0.24]
    );

    // Waist and hips
    addPart(
        new THREE.SphereGeometry(1, 24, 24),
        clothes,
        0, 1.02, 0,
        female ? [0.34, 0.27, 0.23] : [0.37, 0.25, 0.23]
    );

    // Neck
    addPart(
        new THREE.CylinderGeometry(0.105, 0.13, 0.25, 24),
        skin, 0, 2.14, 0
    );

    // Head
    const head = addPart(
        new THREE.SphereGeometry(1, 32, 32),
        skin, 0, 2.48, 0,
        [0.29, 0.37, 0.27]
    );

    // Ears
    for (const side of [-1, 1]) {
        addPart(
            new THREE.SphereGeometry(0.075, 16, 16),
            skin, side * 0.29, 2.47, 0
        );
    }

    // Hair cap
    addPart(
        new THREE.SphereGeometry(1, 32, 24),
        hair, 0, 2.69, -0.045,
        female ? [0.31, 0.23, 0.29] : [0.30, 0.17, 0.28]
    );

    if (female) {
        // Long hair at the back and sides
        addPart(
            new THREE.SphereGeometry(1, 24, 24),
            hair, 0, 2.38, -0.17,
            [0.31, 0.39, 0.15]
        );

        for (const side of [-1, 1]) {
            addPart(
                new THREE.SphereGeometry(1, 20, 20),
                hair, side * 0.25, 2.39, -0.015,
                [0.09, 0.34, 0.12]
            );
        }
    }

    // Face details
    const eyeMaterial = new THREE.MeshStandardMaterial({
        color: "#241a16"
    });

    const white = new THREE.MeshStandardMaterial({
        color: "#ffffff"
    });

    for (const side of [-1, 1]) {
        addPart(
            new THREE.SphereGeometry(0.045, 16, 16),
            white, side * 0.105, 2.51, 0.238
        );

        addPart(
            new THREE.SphereGeometry(0.023, 16, 16),
            eyeMaterial, side * 0.105, 2.51, 0.276
        );
    }

    // Nose and mouth
    addPart(
        new THREE.SphereGeometry(0.045, 16, 16),
        skin, 0, 2.43, 0.27,
        [0.65, 1, 0.75]
    );

    const mouthMaterial = new THREE.MeshStandardMaterial({
        color: "#793f3b"
    });

    addPart(
        new THREE.BoxGeometry(0.10, 0.018, 0.018),
        mouthMaterial, 0, 2.355, 0.267
    );

    // Shoulders
    for (const side of [-1, 1]) {
        addPart(
            new THREE.SphereGeometry(0.19, 24, 24),
            clothes, side * 0.43, 1.86, 0,
            [1, 1, 0.9]
        );
    }

    // Arms and legs
    const armWidth = female ? 0.105 : 0.12;
    const legWidth = female ? 0.145 : 0.17;

    const armLeft = addLimb(armWidth, 0.75, skin, -0.55, 1.53, 0);
    const armRight = addLimb(armWidth, 0.75, skin, 0.55, 1.53, 0);

    const legLeft = addLimb(legWidth, 0.88, clothes, -0.22, 0.53, 0, true);
    const legRight = addLimb(legWidth, 0.88, clothes, 0.22, 0.53, 0, true);

    avatar.userData = {
        head,
        body,
        armLeft,
        armRight,
        legLeft,
        legRight
    };

    scene.add(avatar);
}



function loadSquatSource() {
    if (!squatSourcePromise) {
        const loader = new GLTFLoader();

        squatSourcePromise = new Promise((resolve, reject) => {
            loader.load(
                "/static/models/squat-animation.glb",
                resolve,
                undefined,
                reject
            );
        });
    }

    return squatSourcePromise;
}

async function setupSquatAnimation(targetScene, loadingAvatar) {
    const status = document.getElementById("workoutStatus");

    try {
        if (status) status.textContent = "Loading realistic squat animation...";

        const sourceGltf = await loadSquatSource();

        if (avatar !== loadingAvatar || avatar.userData.model !== targetScene) {
            return;
        }

        let sourceMesh = null;
        let targetMesh = null;

        sourceGltf.scene.traverse((object) => {
            if (object.isSkinnedMesh && !sourceMesh) {
                sourceMesh = object;
            }
        });

        targetScene.traverse((object) => {
            if (object.isSkinnedMesh && object.name === "Body") {
                targetMesh = object;
            }
        });

        if (!sourceMesh || !targetMesh) {
            throw new Error("Could not find the source or avatar body skeleton.");
        }

        const boneMap = {
            "mixamorigHips": "pelvis",
            "mixamorigSpine": "spine_01",
            "mixamorigSpine1": "spine_02",
            "mixamorigSpine2": "spine_03",
            "mixamorigNeck": "neck_01",
            "mixamorigHead": "Head",

            "mixamorigLeftShoulder": "clavicle_l",
            "mixamorigLeftArm": "upperarm_l",
            "mixamorigLeftForeArm": "lowerarm_l",
            "mixamorigLeftHand": "hand_l",
            "mixamorigLeftUpLeg": "thigh_l",
            "mixamorigLeftLeg": "calf_l",
            "mixamorigLeftFoot": "foot_l",
            "mixamorigLeftToeBase": "ball_l",

            "mixamorigRightShoulder": "clavicle_r",
            "mixamorigRightArm": "upperarm_r",
            "mixamorigRightForeArm": "lowerarm_r",
            "mixamorigRightHand": "hand_r",
            "mixamorigRightUpLeg": "thigh_r",
            "mixamorigRightLeg": "calf_r",
            "mixamorigRightFoot": "foot_r",
            "mixamorigRightToeBase": "ball_r"
        };

        const targetBones = new Set(
            targetMesh.skeleton.bones.map((bone) => bone.name)
        );

        const sourceBones = new Set(
            sourceMesh.skeleton.bones.map((bone) => bone.name)
        );

        const validBoneMap = {};

        for (const [targetName, sourceName] of Object.entries(boneMap)) {
            if (targetBones.has(targetName) && sourceBones.has(sourceName)) {
                validBoneMap[targetName] = sourceName;
            }
        }

        console.log("DAYORA retargeted bone mappings:", validBoneMap);
        console.log("TARGET AVATAR BONES:", [...targetBones]);
        console.log("SOURCE ANIMATION BONES:", [...sourceBones]);

        if (!validBoneMap["mixamorigHips"]) {
            throw new Error(
    "Hip mapping diagnostic | Target: " +
    [...targetBones].filter(n => n.toLowerCase().includes("hip")).join(", ") +
    " | Source: " +
    [...sourceBones].filter(n => n.toLowerCase().includes("pelvis")).join(", ") +
    " | Target mesh: " + targetMesh.name +
    " | Source mesh: " + sourceMesh.name
);
        }

        if (!sourceGltf.animations.length) {
            throw new Error("The downloaded file contains no animation.");
        }

        const retargetedClip = SkeletonUtils.retargetClip(
            targetMesh,
            sourceMesh.skeleton,
            sourceGltf.animations[0],
            {
                hip: "pelvis",
                names: validBoneMap,
                preserveBoneMatrix: true,
                preserveBonePositions: true,
                useFirstFramePosition: false,
                fps: 30
            }
        );

        if (avatar !== loadingAvatar) return;

        avatarMixer = new THREE.AnimationMixer(targetScene);
        workoutAction = avatarMixer.clipAction(retargetedClip);
        workoutAction.setLoop(THREE.LoopRepeat, Infinity);
        workoutAction.play();
        workoutAction.paused = true;

        console.log("DAYORA realistic squat animation ready:", retargetedClip.duration);

        if (status) {
            status.textContent = "Realistic squat animation ready! Press Start Workout.";
        }

    } catch (error) {
        console.error("DAYORA squat animation error:", error);

        if (avatar === loadingAvatar && status) {
            status.textContent = "Squat animation could not load: " + error.message;
        }
    }
}

function getWorkoutBones() {
    if (!avatar || !avatar.userData.model) return null;

    if (!avatar.userData.workoutBones) {
        const model = avatar.userData.model;
        const allObjects = [];

        model.traverse((object) => {
            allObjects.push(object);
        });

        const find = (boneName) => {
            const target = boneName.toLowerCase();

            return allObjects.find((object) => {
                const name = (object.name || "").toLowerCase();
                return name === ("mixamorig" + target) ||
                       name === ("mixamorig" + target) ||
                       name.endsWith(":" + target) ||
                       name.endsWith("_" + target);
            }) || null;
        };

        const bones = {
            hips: find("Hips"),
            spine: find("Spine"),
            spine2: find("Spine2"),
            leftArm: find("LeftArm"),
            rightArm: find("RightArm"),
            leftForeArm: find("LeftForeArm"),
            rightForeArm: find("RightForeArm"),
            leftUpLeg: find("LeftUpLeg"),
            rightUpLeg: find("RightUpLeg"),
            leftLeg: find("LeftLeg"),
            rightLeg: find("RightLeg"),
            leftShoulder: find("LeftShoulder"),
            rightShoulder: find("RightShoulder")
        };

        for (const bone of Object.values(bones)) {
            if (bone && !bone.userData.dayoraBaseQuaternion) {
                bone.userData.dayoraBaseQuaternion =
                    bone.quaternion.clone();
            }
        }

        avatar.userData.workoutBones = bones;

        const found = Object.entries(bones)
            .filter(([name, bone]) => bone)
            .map(([name]) => name);

        console.log("DAYORA bones found:", found);
    }

    return avatar.userData.workoutBones;
}

function resetPose() {
    if (!avatar) return;

    avatar.position.y = 0;

    const bones = getWorkoutBones();
    if (!bones) return;

    for (const bone of Object.values(bones)) {
        if (bone && bone.userData.dayoraBaseQuaternion) {
            bone.quaternion.copy(
                bone.userData.dayoraBaseQuaternion
            );
        }
    }
}

function animateWorkout() {
    if (!avatar) return;

    const bones = getWorkoutBones();

    if (!bones) return;

    const movement = Math.sin(phase);
    const amount = (1 - Math.cos(phase)) / 2;

    resetPose();

    const rotate = (bone, axis, angle) => {
        if (!bone) return;

        if (axis === "x") bone.rotateX(angle);
        if (axis === "y") bone.rotateY(angle);
        if (axis === "z") bone.rotateZ(angle);
    };

    switch (currentWorkout) {

        case "squats":
            // Deep, visible squat
            avatar.position.y = -0.28 * amount;

            rotate(bones.hips, "x", 0.45 * amount);
            rotate(bones.spine, "x", -0.28 * amount);
            rotate(bones.spine2, "x", -0.12 * amount);

            rotate(bones.leftUpLeg, "x", -1.05 * amount);
            rotate(bones.rightUpLeg, "x", -1.05 * amount);

            rotate(bones.leftLeg, "x", 1.55 * amount);
            rotate(bones.rightLeg, "x", 1.55 * amount);

            rotate(bones.leftArm, "z", -0.55 * amount);
            rotate(bones.rightArm, "z", 0.55 * amount);
            break;

        case "curls":
            // Clearly visible elbow bending
            rotate(bones.leftArm, "z", -0.35);
            rotate(bones.rightArm, "z", 0.35);

            rotate(bones.leftForeArm, "x", -2.0 * amount);
            rotate(bones.rightForeArm, "x", -2.0 * amount);

            rotate(bones.spine, "x", 0.08 * amount);
            break;

        case "jumping":
            // Arms rise overhead and legs spread
            avatar.position.y = 0.20 * amount;

            rotate(bones.leftArm, "z", -2.35 * amount);
            rotate(bones.rightArm, "z", 2.35 * amount);

            rotate(bones.leftUpLeg, "z", -0.55 * amount);
            rotate(bones.rightUpLeg, "z", 0.55 * amount);

            rotate(bones.leftLeg, "x", 0.12 * amount);
            rotate(bones.rightLeg, "x", 0.12 * amount);
            break;

        case "yoga":
            // Wide overhead stretch with gentle movement
            rotate(bones.leftArm, "z", -1.75);
            rotate(bones.rightArm, "z", 1.75);

            rotate(bones.leftForeArm, "x", -0.20);
            rotate(bones.rightForeArm, "x", -0.20);

            rotate(bones.spine, "z", movement * 0.18);
            rotate(bones.spine2, "z", movement * 0.08);
            break;

        case "running":
            // Larger alternating leg and arm swings
            avatar.position.y = 0.16 * Math.abs(movement);

            rotate(bones.leftUpLeg, "x", 1.05 * movement);
            rotate(bones.rightUpLeg, "x", -1.05 * movement);

            rotate(bones.leftLeg, "x", 1.15 * Math.max(0, -movement));
            rotate(bones.rightLeg, "x", 1.15 * Math.max(0, movement));

            rotate(bones.leftArm, "x", -0.85 * movement);
            rotate(bones.rightArm, "x", 0.85 * movement);

            rotate(bones.leftForeArm, "x", -0.55);
            rotate(bones.rightForeArm, "x", -0.55);
            break;
    }
}

async function finishWorkout() {
    if (workoutSaved || savingWorkout) return;

    isRunning = false;

    if (workoutAction && avatarMixer) {
        workoutAction.paused = false;
        workoutAction.time = 0;
        avatarMixer.update(0);
        workoutAction.paused = true;
    } else {
        resetPose();
    }

    const exerciseNames = {
        squats: "Squats",
        curls: "Bicep Curls",
        jumping: "Jumping Jacks",
        yoga: "Yoga",
        running: "Running"
    };

    const exerciseName = exerciseNames[currentWorkout];
    const category = currentWorkout === "yoga"
        ? "yoga"
        : ["running", "jumping"].includes(currentWorkout)
            ? "cardio"
            : "strength";

    const duration = Math.max(
        1,
        Math.ceil((Date.now() - (workoutStartedAt || Date.now())) / 60000)
    );

    const workoutData = {
        workout_name: "DAYORA 3D - " + exerciseName,
        category: category,
        exercise_name: exerciseName,
        difficulty: "Beginner",
        location: "Home",
        duration: duration,
        completed: true,
        notes: "Completed " + repetitions +
            " repetitions in DAYORA 3D Fitness Studio."
    };

    savingWorkout = true;

    document.getElementById("workoutStatus").textContent =
        "Workout completed! Saving to your history...";

    try {
        const response = await fetch("/api/workouts", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(workoutData)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Could not save workout.");
        }

        workoutSaved = true;

        document.getElementById("workoutStatus").textContent =
            "Workout saved! Estimated calories: " +
            result.calories_burned + " kcal";

    } catch (error) {
        document.getElementById("workoutStatus").textContent =
            "Workout finished, but saving failed: " + error.message;

    } finally {
        savingWorkout = false;
    }
}

function animate(time = 0) {
    animationFrame = requestAnimationFrame(animate);

    const delta = lastTime ? Math.min((time - lastTime) / 1000, 0.05) : 0;
    lastTime = time;

    // Built-in idle animation disabled while procedural workout controls are tested.

    if (isRunning && avatar) {
        if (currentWorkout === "squats" && avatarMixer && workoutAction) {
            avatarMixer.update(delta);
            workoutElapsed += delta;

            const duration = Math.max(workoutAction.getClip().duration, 0.1);
            const completedCycles = Math.floor(workoutElapsed / duration);

            while (completedCycles > lastCycle && repetitions < targetReps) {
                repetitions++;
                lastCycle++;

                document.getElementById("repCount").textContent = repetitions;

                if (repetitions >= targetReps) {
                    finishWorkout();
                    break;
                }
            }
        } else {
            phase += delta * 2.5;

            const completedCycles = Math.floor(phase / (Math.PI * 2));

            if (completedCycles > lastCycle) {
                repetitions++;
                lastCycle++;

                document.getElementById("repCount").textContent = repetitions;

                if (repetitions >= targetReps) {
                    finishWorkout();
                }
            }

            animateWorkout();
        }
    }

    if (avatar && !isRunning) {
        avatar.rotation.y = Math.sin(time * 0.0005) * 0.08;
    }

    renderer.render(scene, camera);
}

function resizeScene() {
    if (!container || !renderer) return;

    camera.aspect = container.clientWidth / container.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(container.clientWidth, container.clientHeight);
}

window.switchAvatar = function(style) {
    if (style !== "realistic" && style !== "stylized") return;

    currentStyle = style;
    createAvatar(style, currentGender);
};

window.switchGender = function(gender) {
    if (gender !== "female" && gender !== "male") return;

    currentGender = gender;
    createAvatar(currentStyle, gender);

    document.getElementById("workoutStatus").textContent =
        gender.toUpperCase() + " avatar selected.";
};

window.setWorkout = function(workout) {
    const workouts = ["squats", "curls", "jumping", "yoga", "running"];

    if (!workouts.includes(workout)) return;

    pauseWorkout();
    currentWorkout = workout;
    phase = 0;
    repetitions = 0;
    lastCycle = 0;
    workoutStartedAt = null;
    workoutSaved = false;
    savingWorkout = false;
    workoutElapsed = 0;

    if (workoutAction && avatarMixer) {
        workoutAction.paused = false;
        workoutAction.time = 0;
        avatarMixer.update(0);
        workoutAction.paused = true;
    }

    document.getElementById("repCount").textContent = 0;
    document.getElementById("workoutStatus").textContent =
        workout.toUpperCase() + " selected. Press Start Workout!";
};

window.startWorkout = function() {
    if (savingWorkout) return;

    if (currentWorkout === "squats" && !workoutAction) {
        document.getElementById("workoutStatus").textContent =
            "Please wait for the squat animation to finish loading.";
        return;
    }

    const input = document.getElementById("targetReps");
    targetReps = Math.max(1, Math.min(100, Number(input.value) || 10));

    if (repetitions >= targetReps) {
        repetitions = 0;
        phase = 0;
        lastCycle = 0;
        workoutStartedAt = null;
        workoutSaved = false;
        document.getElementById("repCount").textContent = 0;
    }

    if (!workoutStartedAt) {
        workoutStartedAt = Date.now();
    }

    isRunning = true;

    if (currentWorkout === "squats" && workoutAction) {
        workoutAction.paused = false;
    }

    document.getElementById("workoutStatus").textContent =
        "Workout in progress: " + currentWorkout.toUpperCase();
};

window.pauseWorkout = function() {
    isRunning = false;

    if (currentWorkout === "squats" && workoutAction) {
        workoutAction.paused = true;
    } else {
        resetPose();
    }

    const status = document.getElementById("workoutStatus");

    if (status && repetitions < targetReps) {
        status.textContent = "Workout paused. Reps completed: " + repetitions;
    }
};

window.addEventListener("beforeunload", () => {
    cancelAnimationFrame(animationFrame);
    renderer?.dispose();
});
