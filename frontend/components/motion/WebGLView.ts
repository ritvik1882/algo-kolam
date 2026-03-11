import * as THREE from 'three';
import { MotionCanvasApp } from './MotionCanvasApp';
import InteractiveControls from './InteractiveControls';
import Particles from './Particles';
import { generatedKolamImages } from '../../utils/kolamImageGenerator';

export default class WebGLView {
	app: MotionCanvasApp;
	gutter: number;
	rotationSpeed: number;
	disableRotation: boolean;
	scene: THREE.Scene;
	camera: THREE.PerspectiveCamera;
	renderer: THREE.WebGLRenderer;
	clock: THREE.Clock;
	interactive: InteractiveControls;
	particles: Particles;
	initialContainerRotationZ: number;
	fovHeight: number = 0;
    isLoading: boolean = false;
	currLocalIndex: number = 0;

	constructor(app: MotionCanvasApp) {
		this.app = app;
		this.gutter = 48;
		this.rotationSpeed = 0.03;
		this.disableRotation = false;

		this.initThree();
		this.initParticles();
		this.initControls();

		this.initialContainerRotationZ = 0;

        this.loadInitialKolam();
	}

	async fetchNextFromBuffer() {
		const controller = new AbortController();
		const timeout = setTimeout(() => controller.abort(), 5000);
		try {
			const response = await fetch('/api/kolam/next', { signal: controller.signal });
			if (!response.ok) {
				return null;
			}
			const data = await response.json();
			return typeof data?.image_data === 'string' ? data.image_data : null;
		} finally {
			clearTimeout(timeout);
		}
	}

	async requestBufferRefill() {
		try {
			await fetch('/api/generate', { method: 'POST' });
		} catch {
			// noop: local fallback will still work
		}
	}

    async loadInitialKolam() {
        if (this.isLoading) return;
        this.isLoading = true;
        try {
			const imageUrl = await this.fetchNextFromBuffer();
			if (!imageUrl) {
				await this.requestBufferRefill();
				throw new Error('Buffer warming');
			}
			this.goto(imageUrl);
        } catch (error) {
            console.warn('Backend unavailable, using local images');
            this.gotoLocalFallback();
        } finally {
            this.isLoading = false;
        }
    }

	gotoLocalFallback() {
		const url = generatedKolamImages[this.currLocalIndex % generatedKolamImages.length];
		this.currLocalIndex++;
		this.goto(url);
	}

	initThree() {
		this.scene = new THREE.Scene();
		this.camera = new THREE.PerspectiveCamera(50, this.app.container.clientWidth / this.app.container.clientHeight, 1, 10000);
		this.camera.position.z = 300;
		this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
		this.clock = new THREE.Clock(true);
	}
	
	initControls() {
		this.interactive = new InteractiveControls(this.camera, this.renderer.domElement);
	}

	initParticles() {
		this.particles = new Particles(this);
		this.scene.add(this.particles.container);
	}

	destroy() {
		this.interactive.disable();
		this.particles.destroy();
		this.renderer.dispose();
	}

	update() {
		const delta = this.clock.getDelta();
		if (this.particles) {
			this.particles.update(delta);
			if (this.disableRotation) {
				this.particles.container.rotation.z = this.initialContainerRotationZ;
			} else if (this.rotationSpeed !== 0) {
				this.particles.container.rotation.z += this.rotationSpeed * delta;
			}
		}
	}

	draw() {
		this.renderer.render(this.scene, this.camera);
	}

	goto(url: string) {
        const src = url;
		if (this.particles.isInitialized) {
            this.particles.hide(true).then(() => {
				this.particles.init(src);
				this.interactive.enable();
			});
        } else {
            this.particles.init(src);
			this.interactive.enable();
        }
	}

	async next() {
        if (this.isLoading) return;
        this.isLoading = true;
		try {
			const imageUrl = await this.fetchNextFromBuffer();
			if (!imageUrl) {
				await this.requestBufferRefill();
				throw new Error('No ready image in local buffer');
			}
			this.goto(imageUrl);
        } catch (error) {
            console.warn('Backend unavailable, cycling local images');
			this.gotoLocalFallback();
        } finally {
            this.isLoading = false;
        }
	}

	resize() {
		if (!this.renderer) return;
		const width = this.app.container.clientWidth;
		const height = this.app.container.clientHeight;

		if (width === 0 || height === 0) return;

		this.camera.aspect = width / height;
		this.camera.updateProjectionMatrix();

		this.fovHeight = 2 * Math.tan((this.camera.fov * Math.PI) / 180 / 2) * this.camera.position.z;

		this.renderer.setSize(width, height);

		if (this.interactive) this.interactive.resize();
		if (this.particles) this.particles.resize();
	}
}