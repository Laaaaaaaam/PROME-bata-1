var currentPage = 1;
var totalPages = 1;
var pageSize = 20;

const CLASS_COLORS = [
    '#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4', '#ffeaa7',
    '#dfe6e9', '#fd79a8', '#a29bfe', '#6c5ce7', '#00b894'
];

function getAuthHeaders() {
    return {
        'Authorization': 'Basic ' + btoa('admin:' + (localStorage.getItem('adminPass') || ''))
    };
}

async function loadDataset(name) {
    currentDataset = name;
    currentImage = '';
    boxes = [];

    document.querySelectorAll('.dataset-item').forEach(el => el.classList.remove('active'));
    document.querySelector(`.dataset-item[data-name="${name}"]`)?.classList.add('active');

    try {
        const response = await fetch(`/admin/yolo/datasets/${name}`, {
            headers: getAuthHeaders()
        });
        const data = await response.json();
        classes = data.classes || [];

        updateClassSelect();
        loadImages(1);
    } catch (e) {
        console.error('Failed to load dataset:', e);
    }

    document.getElementById('image-list').style.display = 'block';
}

function updateClassSelect() {
    const select = document.getElementById('class-select');
    select.innerHTML = '';
    classes.forEach((cls, i) => {
        const opt = document.createElement('option');
        opt.value = i;
        opt.textContent = `${i}: ${cls}`;
        opt.style.color = CLASS_COLORS[i % CLASS_COLORS.length];
        select.appendChild(opt);
    });
    if (classes.length === 0) {
        const opt = document.createElement('option');
        opt.value = 0;
        opt.textContent = 'Class 0';
        select.appendChild(opt);
    }
}

async function loadImages(page) {
    currentPage = page;
    const grid = document.getElementById('image-grid');
    const pagination = document.getElementById('pagination');

    grid.innerHTML = '<div class="loading">Loading...</div>';

    try {
        const response = await fetch(
            `/admin/yolo/datasets/${currentDataset}/images?page=${page}&size=${pageSize}`,
            { headers: getAuthHeaders() }
        );
        const data = await response.json();

        grid.innerHTML = '';
        data.items.forEach(imgName => {
            const img = document.createElement('img');
            img.src = `/admin/yolo/datasets/${currentDataset}/images/${imgName}`;
            img.className = 'image-thumb';
            img.title = imgName;
            img.onclick = () => selectImage(imgName);
            if (imgName === currentImage) {
                img.classList.add('active');
            }
            grid.appendChild(img);
        });

        totalPages = Math.ceil(data.total / pageSize);
        pagination.innerHTML = '';
        if (page > 1) {
            const prev = document.createElement('button');
            prev.textContent = 'Prev';
            prev.onclick = () => loadImages(page - 1);
            pagination.appendChild(prev);
        }
        const info = document.createElement('span');
        info.textContent = ` ${page}/${totalPages} (${data.total} images) `;
        pagination.appendChild(info);
        if (data.has_more) {
            const next = document.createElement('button');
            next.textContent = 'Next';
            next.onclick = () => loadImages(page + 1);
            pagination.appendChild(next);
        }
    } catch (e) {
        console.error('Failed to load images:', e);
        grid.innerHTML = '<div class="empty-state">Failed to load images</div>';
    }
}

async function selectImage(imgName) {
    currentImage = imgName;
    boxes = [];
    selectedBoxIndex = -1;

    document.querySelectorAll('.image-thumb').forEach(el => el.classList.remove('active'));
    event.target.classList.add('active');

    const canvas = document.getElementById('canvas');
    const ctx = canvas.getContext('2d');
    const img = document.getElementById('preview-img');

    img.src = `/admin/yolo/datasets/${currentDataset}/images/${imgName}`;
    img.onload = async () => {
        canvas.width = img.naturalWidth;
        canvas.height = img.naturalHeight;
        ctx.drawImage(img, 0, 0);

        try {
            const response = await fetch(
                `/admin/yolo/datasets/${currentDataset}/labels/${imgName}`,
                { headers: getAuthHeaders() }
            );
            if (response.ok) {
                const labels = await response.json();
                labels.forEach(label => {
                    boxes.push({
                        x: label.x * canvas.width,
                        y: label.y * canvas.height,
                        w: label.w * canvas.width,
                        h: label.h * canvas.height,
                        cls: label.cls
                    });
                });
                redraw();
            }
        } catch (e) {
            console.log('No existing labels');
        }
    };
}

function redraw() {
    const canvas = document.getElementById('canvas');
    const ctx = canvas.getContext('2d');
    const img = document.getElementById('preview-img');

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img, 0, 0);

    boxes.forEach((box, i) => {
        const color = CLASS_COLORS[box.cls % CLASS_COLORS.length];
        ctx.strokeStyle = color;
        ctx.lineWidth = i === selectedBoxIndex ? 3 : 2;
        ctx.strokeRect(box.x, box.y, box.w, box.h);

        ctx.fillStyle = color + '33';
        ctx.fillRect(box.x, box.y, box.w, box.h);

        ctx.fillStyle = color;
        ctx.font = '12px Arial';
        const label = classes[box.cls] || `Class ${box.cls}`;
        ctx.fillText(label, box.x, box.y - 5);
    });

    updateBoxList();
}

function updateBoxList() {
    const ul = document.getElementById('boxes-ul');
    ul.innerHTML = '';

    boxes.forEach((box, i) => {
        const li = document.createElement('li');
        li.className = i === selectedBoxIndex ? 'selected' : '';
        li.innerHTML = `
            <span class="box-info" style="color: ${CLASS_COLORS[box.cls % CLASS_COLORS.length]}">
                ${classes[box.cls] || 'Class ' + box.cls}: (${box.x.toFixed(0)}, ${box.y.toFixed(0)})
            </span>
            <span class="box-delete" onclick="deleteBox(${i})">×</span>
        `;
        li.onclick = (e) => {
            if (!e.target.classList.contains('box-delete')) {
                selectedBoxIndex = i;
                redraw();
            }
        };
        ul.appendChild(li);
    });
}

function deleteBox(index) {
    boxes.splice(index, 1);
    if (selectedBoxIndex === index) {
        selectedBoxIndex = -1;
    } else if (selectedBoxIndex > index) {
        selectedBoxIndex--;
    }
    redraw();
}

function clearBoxes() {
    boxes = [];
    selectedBoxIndex = -1;
    redraw();
}

function deleteSelected() {
    if (selectedBoxIndex >= 0) {
        deleteBox(selectedBoxIndex);
    }
}

async function uploadImages() {
    const input = document.getElementById('uploader');
    if (!input.files.length) {
        alert('Please select images to upload');
        return;
    }

    if (!currentDataset) {
        alert('Please select a dataset first');
        return;
    }

    const formData = new FormData();
    formData.append('dataset', currentDataset);

    for (const file of input.files) {
        const fd = new FormData();
        fd.append('dataset', currentDataset);
        fd.append('file', file);

        try {
            const response = await fetch('/admin/yolo/upload', {
                method: 'POST',
                body: fd,
                headers: getAuthHeaders()
            });
            if (!response.ok) {
                const err = await response.json();
                alert(`Failed to upload ${file.name}: ${err.detail}`);
            }
        } catch (e) {
            alert(`Failed to upload ${file.name}: ${e.message}`);
        }
    }

    input.value = '';
    loadImages(currentPage);
}

async function saveBoxes() {
    if (!currentDataset || !currentImage) {
        alert('Please select a dataset and image first');
        return;
    }

    const canvas = document.getElementById('canvas');
    const normalizedBoxes = boxes.map(b => ({
        cls: b.cls,
        x: b.x / canvas.width,
        y: b.y / canvas.height,
        w: b.w / canvas.width,
        h: b.h / canvas.height
    }));

    const formData = new FormData();
    formData.append('dataset', currentDataset);
    formData.append('img', currentImage);
    formData.append('boxes', JSON.stringify(normalizedBoxes));

    try {
        const response = await fetch('/admin/yolo/annotate', {
            method: 'POST',
            body: formData,
            headers: getAuthHeaders()
        });
        if (response.ok) {
            alert('Annotation saved!');
        } else {
            const err = await response.json();
            alert('Failed to save: ' + err.detail);
        }
    } catch (e) {
        alert('Failed to save: ' + e.message);
    }
}

function initCanvas() {
    const canvas = document.getElementById('canvas');
    const ctx = canvas.getContext('2d');

    canvas.onmousedown = (e) => {
        if (!currentImage) return;

        const rect = canvas.getBoundingClientRect();
        const scaleX = canvas.width / rect.width;
        const scaleY = canvas.height / rect.height;
        startX = (e.clientX - rect.left) * scaleX;
        startY = (e.clientY - rect.top) * scaleY;
        isDrawing = true;

        const cls = parseInt(document.getElementById('class-select').value) || 0;
        currentBox = { x: startX, y: startY, w: 0, h: 0, cls: cls };
    };

    canvas.onmousemove = (e) => {
        if (!isDrawing || !currentBox) return;

        const rect = canvas.getBoundingClientRect();
        const scaleX = canvas.width / rect.width;
        const scaleY = canvas.height / rect.height;
        const currentX = (e.clientX - rect.left) * scaleX;
        const currentY = (e.clientY - rect.top) * scaleY;

        currentBox.w = currentX - startX;
        currentBox.h = currentY - startY;

        redraw();
        const color = CLASS_COLORS[currentBox.cls % CLASS_COLORS.length];
        ctx.strokeStyle = color;
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 5]);
        ctx.strokeRect(currentBox.x, currentBox.y, currentBox.w, currentBox.h);
        ctx.setLineDash([]);
    };

    canvas.onmouseup = () => {
        if (isDrawing && currentBox) {
            if (Math.abs(currentBox.w) > 5 && Math.abs(currentBox.h) > 5) {
                if (currentBox.w < 0) {
                    currentBox.x += currentBox.w;
                    currentBox.w = -currentBox.w;
                }
                if (currentBox.h < 0) {
                    currentBox.y += currentBox.h;
                    currentBox.h = -currentBox.h;
                }
                boxes.push(currentBox);
                selectedBoxIndex = boxes.length - 1;
            }
        }
        isDrawing = false;
        currentBox = null;
        redraw();
    };

    canvas.onmouseleave = () => {
        if (isDrawing) {
            isDrawing = false;
            currentBox = null;
            redraw();
        }
    };

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Delete' || e.key === 'Backspace') {
            if (selectedBoxIndex >= 0 && document.activeElement.tagName !== 'INPUT') {
                deleteBox(selectedBoxIndex);
                e.preventDefault();
            }
        }
        if (e.key === 'Escape') {
            selectedBoxIndex = -1;
            redraw();
        }
    });
}

document.addEventListener('DOMContentLoaded', initCanvas);

async function startTraining() {
    if (!currentDataset) {
        alert('Please select a dataset first');
        return;
    }

    const epochs = parseInt(document.getElementById('train-epochs').value) || 50;
    const imgsz = parseInt(document.getElementById('train-imgsz').value) || 640;

    const formData = new FormData();
    formData.append('dataset', currentDataset);
    formData.append('epochs', epochs);
    formData.append('imgsz', imgsz);

    try {
        const response = await fetch('/admin/yolo/train', {
            method: 'POST',
            body: formData,
            headers: getAuthHeaders()
        });

        if (response.status === 409) {
            alert('Training already in progress');
            return;
        }

        if (!response.ok) {
            const err = await response.json();
            alert('Failed to start training: ' + err.detail);
            return;
        }

        const data = await response.json();
        currentTaskId = data.task_id;

        document.getElementById('trainBtn').style.display = 'none';
        document.getElementById('stopTrainBtn').style.display = 'inline-block';
        document.getElementById('train-progress').style.display = 'block';
        document.getElementById('train-result').style.display = 'none';
        document.getElementById('trainProg').value = 0;
        document.getElementById('train-status').textContent = 'Starting...';

        trainEventSource = new EventSource(
            `/admin/yolo/train/stream?task_id=${currentTaskId}&token=${token}`
        );

        trainEventSource.onmessage = (e) => {
            const d = JSON.parse(e.data);
            document.getElementById('trainProg').value = d.pct || 0;

            if (d.epoch !== undefined) {
                document.getElementById('train-status').textContent = 
                    `Epoch ${d.epoch}/${d.total_epochs} (${d.pct}%) - Loss: ${(d.loss || 0).toFixed(4)}`;
            } else if (d.status) {
                document.getElementById('train-status').textContent = d.status;
            }

            if (d.status === 'completed' || d.pct >= 100) {
                trainEventSource.close();
                trainEventSource = null;
                document.getElementById('trainBtn').style.display = 'inline-block';
                document.getElementById('stopTrainBtn').style.display = 'none';
                document.getElementById('train-status').textContent = 'Training completed!';
                document.getElementById('train-result').style.display = 'block';
                document.getElementById('train-result-text').textContent = 'Model saved successfully!';
                document.getElementById('download-model').href = `/admin/yolo/runs/${currentTaskId}/model`;
                document.getElementById('download-model').style.display = 'inline';
                loadRuns();
            } else if (d.status === 'error') {
                trainEventSource.close();
                trainEventSource = null;
                document.getElementById('trainBtn').style.display = 'inline-block';
                document.getElementById('stopTrainBtn').style.display = 'none';
                document.getElementById('train-status').textContent = 'Error: ' + (d.error || 'Unknown error');
            }
        };

        trainEventSource.onerror = () => {
            trainEventSource.close();
            trainEventSource = null;
            document.getElementById('trainBtn').style.display = 'inline-block';
            document.getElementById('stopTrainBtn').style.display = 'none';
            document.getElementById('train-status').textContent = 'Connection lost';
        };

    } catch (e) {
        alert('Failed to start training: ' + e.message);
    }
}

async function stopTraining() {
    try {
        const response = await fetch('/admin/yolo/train/stop', {
            method: 'POST',
            headers: getAuthHeaders()
        });

        if (trainEventSource) {
            trainEventSource.close();
            trainEventSource = null;
        }

        document.getElementById('trainBtn').style.display = 'inline-block';
        document.getElementById('stopTrainBtn').style.display = 'none';
        document.getElementById('train-status').textContent = 'Training stopped';

    } catch (e) {
        alert('Failed to stop training: ' + e.message);
    }
}

async function loadRuns() {
    const runsList = document.getElementById('runs-list');
    runsList.innerHTML = '<div class="loading">Loading...</div>';

    try {
        const response = await fetch('/admin/yolo/runs', {
            headers: getAuthHeaders()
        });
        const runs = await response.json();

        runsList.innerHTML = '';
        if (runs.length === 0) {
            runsList.innerHTML = '<div class="empty-state">No training runs</div>';
            return;
        }

        runs.forEach(run => {
            const div = document.createElement('div');
            div.className = 'run-item';
            div.innerHTML = `
                <span>${run.task_id}</span>
                ${run.has_model ? 
                    `<a href="/admin/yolo/runs/${run.task_id}/model" download>Download</a>` : 
                    '<span style="color:#999">No model</span>'}
            `;
            runsList.appendChild(div);
        });
    } catch (e) {
        runsList.innerHTML = '<div class="empty-state">Failed to load runs</div>';
    }
}

async function checkTrainingStatus() {
    try {
        const response = await fetch('/admin/yolo/train/status', {
            headers: getAuthHeaders()
        });
        const data = await response.json();

        if (data.is_training) {
            document.getElementById('trainBtn').style.display = 'none';
            document.getElementById('stopTrainBtn').style.display = 'inline-block';
            document.getElementById('train-progress').style.display = 'block';
            document.getElementById('train-status').textContent = 'Training in progress...';
            currentTaskId = data.task_id;
        }
    } catch (e) {
        console.error('Failed to check training status:', e);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    loadRuns();
    checkTrainingStatus();
});
