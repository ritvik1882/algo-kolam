import * as THREE from 'three';
import InteractiveControls from './InteractiveControls';
import Particles from '../motion/Particles';

export default class WebGLView {

	constructor(app, gui) {
		this.app = app;

		this.gutter = 48; // visual gap from screen edges in pixels

		// radians per second
		this.rotationSpeed = 0.03; // Initialize with a default value
		this.disableRotation = false; // New property for the checkbox
		this.isLoading = false;

		// Local fallback images (used when backend is unavailable)
		this.samples = [
			'/images/1.png',
			'/images/2.png',
			'/images/3.png',
			'/images/4.png',
			'/images/5.png',
			'/images/6.png',
		];

		this.initThree();
		this.initParticles();
		this.initControls();

		// Store initial rotation (0 radians) after particles are initialized
		this.initialContainerRotationZ = 0;

		this.loadInitialKolam();
	}

	async loadInitialKolam() {
		try {
			const response = await fetch('/api/kolam/next');
			if (response.ok) {
				const data = await response.json();
				this.gotoUrl(data.image_data);
				return;
			}
		} catch (e) {
			console.warn('Backend unavailable, using local images');
		}
		// Fallback to local images
		this.currSample = ~~(Math.random() * this.samples.length);
		this.gotoUrl(this.samples[this.currSample]);
	}

	initThree() {
		// scene
		this.scene = new THREE.Scene();

		// camera
		this.camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 1, 10000);
		this.camera.position.z = 300;

		// renderer
        this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });

        // clock
		this.clock = new THREE.Clock(true);
	}

	initControls() {
		this.interactive = new InteractiveControls(this.camera, this.renderer.domElement);
	}

	initParticles() {
		this.particles = new Particles(this);
		this.scene.add(this.particles.container);
	}

	// ---------------------------------------------------------------------------------------------
	// PUBLIC
	// ---------------------------------------------------------------------------------------------

	update() {
		const delta = this.clock.getDelta();

		if (this.particles) {
			this.particles.update(delta);

			if (this.disableRotation) {
				// Revert to initial state (0 radians) if rotation is disabled
				this.particles.container.rotation.z = this.initialContainerRotationZ;
			} else if (this.rotationSpeed !== 0) {
				// Apply rotation only if not disabled and speed is not zero
				this.particles.container.rotation.z += this.rotationSpeed * delta;
			}
		}
	}

	draw() {
		this.renderer.render(this.scene, this.camera);
	}


	gotoUrl(url) {
		if (this.currUrl == null) {
			this.particles.init(url);
			this.interactive.enable();
		} else {
			this.particles.hide(true).then(() => {
				this.particles.init(url);
				this.interactive.enable();
			});
		}
		this.currUrl = url;
	}

	async next() {
		if (this.isLoading) return;
		this.isLoading = true;
		try {
			const response = await fetch('/api/generate', { method: 'POST' });
			if (response.ok) {
				const data = await response.json();
				this.gotoUrl(data.image_data);
				return;
			}
		} catch (e) {
			console.warn('Backend unavailable, cycling local images');
		} finally {
			this.isLoading = false;
		}
		// Fallback: cycle through local images
		this.currSample = ((this.currSample || 0) + 1) % this.samples.length;
		this.gotoUrl(this.samples[this.currSample]);
	}

	// ---------------------------------------------------------------------------------------------
	// EVENT HANDLERS
	// ---------------------------------------------------------------------------------------------

	resize() {
		if (!this.renderer) return;
		const width = window.innerWidth;
		const height = window.innerHeight;
		this.camera.aspect = width / height;
		this.camera.updateProjectionMatrix();

		this.fovHeight = 2 * Math.tan((this.camera.fov * Math.PI) / 180 / 2) * this.camera.position.z;

		this.renderer.setSize(width, height);

		if (this.interactive) this.interactive.resize();
		if (this.particles) this.particles.resize();
	}
}