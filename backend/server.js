const express = require('express');
const path = require('path');
const cors = require('cors');
const app = express();
const port = 3000;

app.use(cors());

// Serve built frontend assets (switch between frontend/dist and frontend-legacy/dist)
const FRONTEND = process.env.KOLAM_FRONTEND || 'react';
const frontendDist = FRONTEND === 'react'
    ? path.join(__dirname, '..', 'frontend', 'dist')
    : path.join(__dirname, '..', 'frontend-legacy', 'dist');

app.use(express.static(frontendDist));
app.use('/generated', express.static(path.join(__dirname, '..', 'generated_kolams')));
app.use(express.json());

// API endpoint for image generation
app.post('/generate-image', (req, res) => {
    const { prompt } = req.body;

    console.log(`Received request to generate image with prompt: "${prompt}".`);

    const { spawn } = require('child_process');
    const pythonProcess = spawn('python3', [path.join(__dirname, 'generate_kolams.py'), prompt]);

    let generatedFilename = '';
    let pythonErrors = '';

    pythonProcess.stdout.on('data', (data) => {
        generatedFilename += data.toString();
    });

    pythonProcess.stderr.on('data', (data) => {
        pythonErrors += data.toString();
        console.error(`Python Error: ${data}`);
    });

    pythonProcess.on('close', (code) => {
        if (code === 0) {
            console.log(`Image generation script finished with code ${code}`);
            const filename = generatedFilename.trim();
            if (filename) {
                const fullImageUrl = `/generated/${filename}`;
                res.json({ success: true, imageUrl: fullImageUrl });
            } else {
                const errorMsg = "Python script did not return a filename.";
                console.error('Image generation failed:', errorMsg);
                res.status(500).json({ success: false, message: 'Image generation failed', error: errorMsg });
            }
        } else {
            const errorMsg = `Image generation script exited with code ${code}. Errors: ${pythonErrors}`;
            console.error('Image generation failed:', errorMsg);
            res.status(500).json({ success: false, message: 'Image generation failed', error: errorMsg });
        }
    });
});

// Start the server
app.listen(port, () => {
    console.log(`Server running at http://localhost:${port}`);
    console.log(`Frontend: ${FRONTEND} (serving from: ${frontendDist})`);
    console.log(`Serving generated images from: ${path.join(__dirname, '..', 'generated_kolams')}`);
});
