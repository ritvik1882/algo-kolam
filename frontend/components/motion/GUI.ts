// FIX: Import the THREE namespace to resolve type errors.
import * as THREE from 'three';
import { GUI as LilGUI } from 'lil-gui';
import { MotionCanvasApp } from './MotionCanvasApp';

export default class GUI {
	app: MotionCanvasApp;
	particlesRandom: number;
	particlesDepth: number;
	particlesSize: number;
	touchRadius: number;
	rotationSpeed: number;
	disableRotation: boolean;
	rangeRandom: [number, number];
	rangeSize: [number, number];
	rangeDepth: [number, number];
	rangeRadius: [number, number];
	rangeRotationSpeed: [number, number];
	gui: LilGUI;

	constructor(app: MotionCanvasApp) {
		this.app = app;

		this.particlesRandom = 2;
		this.particlesDepth = 2;
		this.particlesSize = 0.3;

		this.touchRadius = 0.3;
		this.rotationSpeed = 0.03;
		this.disableRotation = false;

		this.rangeRandom = [1, 10];
		this.rangeSize = [0.3, 4];
		this.rangeDepth = [1, 10];
		this.rangeRadius = [0, 0.5];
		this.rangeRotationSpeed = [0, 0.5];

		this.initLilGUI();
	}

	initLilGUI() {
		this.gui = new LilGUI({ container: this.app.guiContainer });

		this.gui.add(this, 'touchRadius', ...this.rangeRadius).name('Touch radius').onChange(this.onTouchChange.bind(this));
		this.gui.add(this, 'particlesRandom', ...this.rangeRandom).name('Noise').onChange(this.onParticlesChange.bind(this));
		this.gui.add(this, 'particlesDepth', ...this.rangeDepth).name('Depth').onChange(this.onParticlesChange.bind(this));
		this.gui.add(this, 'particlesSize', ...this.rangeSize).name('Particle size').onChange(this.onParticlesChange.bind(this));
		this.gui.add(this, 'rotationSpeed', ...this.rangeRotationSpeed).name('Rotation Speed').onChange(this.onRotationSpeedChange.bind(this));
		this.gui.add(this, 'disableRotation').name('Disable Rotation').onChange(this.onDisableRotationChange.bind(this));
	}

	destroy() {
		this.gui.destroy();
	}
	
	update() {}

	onTouchChange() {
		if (this.app.webgl?.particles?.touch) {
			this.app.webgl.particles.touch.radius = this.touchRadius;
		}
	}

	onParticlesChange() {
		const particles = this.app.webgl?.particles;
		if (particles?.object3D) {
			const uniforms = (particles.object3D.material as THREE.RawShaderMaterial).uniforms;
			uniforms.uRandom.value = this.particlesRandom;
			uniforms.uDepth.value = this.particlesDepth;
			uniforms.uSize.value = this.particlesSize;
		}
	}

	onRotationSpeedChange() {
		if (this.app.webgl) {
			this.app.webgl.rotationSpeed = this.rotationSpeed;
		}
	}

	onDisableRotationChange() {
		if (this.app.webgl) {
			this.app.webgl.disableRotation = this.disableRotation;
			if (this.disableRotation) {
				this.app.webgl.particles.container.rotation.z = this.app.webgl.initialContainerRotationZ;
			}
		}
	}
}
