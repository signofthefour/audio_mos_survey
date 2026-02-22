const express = require('express');
const path = require('path');
const fs = require('fs');
const app = express();
const port = 3000;

const resultsDir = path.join(__dirname, 'results');
if (!fs.existsSync(resultsDir)) {
    fs.mkdirSync(resultsDir);
}

app.use(express.static(path.join(__dirname)));
app.use('/normalized_audio', express.static(path.join(__dirname, 'normalized_audio')));
app.use('/results', express.static(resultsDir));
app.use(express.json());

app.post('/save-results', (req, res) => {
    const { username, results } = req.body;
    if (!username || !results) {
        return res.status(400).send('Missing username or results');
    }
    const filePath = path.join(resultsDir, `${username}.json`);
    try {
        fs.writeFileSync(filePath, JSON.stringify(results, null, 2));
        res.status(200).send('Results saved successfully');
    } catch (error) {
        console.error('Error saving results:', error);
        res.status(500).send('Failed to save results');
    }
});

app.listen(port, () => {
    console.log(`Server running at http://localhost:${port}`);
});