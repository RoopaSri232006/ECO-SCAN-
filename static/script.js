/**
 * ECO SCAN FRONTEND APP CONTROLLER
 * Handles SPA Tab routing, Image Scanner upload/APIs, RAG Chat interface,
 * Settings Vector DB rebuild triggers, and dashboard charts/tables.
 */

document.addEventListener('DOMContentLoaded', () => {
    // ----------------------------------------------------
    // TAB ROUTING CONTROLLER
    // ----------------------------------------------------
    const navButtons = document.querySelectorAll('.nav-btn');
    const contentPanels = document.querySelectorAll('.content-panel');
    const tabTitle = document.getElementById('current-tab-title');
    const tabDesc = document.getElementById('current-tab-desc');

    const tabMetadata = {
        dashboard: {
            title: 'Dashboard Overview',
            desc: 'Monitor scan activity and sustainability impact.'
        },
        scanner: {
            title: 'Material Scanner',
            desc: 'Identify items and retrieve tailored disposal steps.'
        },
        chatbot: {
            title: 'Eco Scan Chatbot',
            desc: 'RAG-enabled AI chat assistant grounded in local guides.'
        },
        sdg12: {
            title: 'SDG 12 Hub',
            desc: 'United Nations Sustainable Consumption and Production guidelines.'
        },
        settings: {
            title: 'System Settings',
            desc: 'Manage the vector search index and configurations.'
        }
    };

    function switchTab(tabId) {
        // Toggle Active Buttons
        navButtons.forEach(btn => {
            if (btn.getAttribute('data-tab') === tabId) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });

        // Toggle Panels
        contentPanels.forEach(panel => {
            if (panel.id === `tab-${tabId}`) {
                panel.classList.add('active');
            } else {
                panel.classList.remove('active');
            }
        });

        // Update Headers
        if (tabMetadata[tabId]) {
            tabTitle.textContent = tabMetadata[tabId].title;
            tabDesc.textContent = tabMetadata[tabId].desc;
        }

        // Fetch fresh stats if dashboard is opened
        if (tabId === 'dashboard') {
            loadDashboardData();
        }
    }

    navButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.getAttribute('data-tab');
            switchTab(tabId);
        });
    });

    // ----------------------------------------------------
    // UTILITY: SIMPLE MARKDOWN PARSER
    // ----------------------------------------------------
    function parseMarkdown(text) {
        if (!text) return '';
        let html = text;
        
        // Escape HTML
        html = html
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");

        // Bold text **bold**
        html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        
        // Bold text *italic* (or bullet subpoints)
        html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');

        // Lists (unordered)
        const lines = html.split('\n');
        let inList = false;
        let formattedLines = [];

        for (let line of lines) {
            const listMatch = line.match(/^(\s*)[-*]\s+(.*)/);
            if (listMatch) {
                if (!inList) {
                    formattedLines.push('<ul>');
                    inList = true;
                }
                formattedLines.push(`<li>${listMatch[2]}</li>`);
            } else {
                if (inList) {
                    formattedLines.push('</ul>');
                    inList = false;
                }
                formattedLines.push(line);
            }
        }
        if (inList) {
            formattedLines.push('</ul>');
        }

        return formattedLines.join('<br>').replace(/<\/ul><br>/g, '</ul>').replace(/<ul><br>/g, '<ul>');
    }

    // ----------------------------------------------------
    // IMAGE SCANNER CONTROLLER
    // ----------------------------------------------------
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const previewContainer = document.getElementById('preview-container');
    const imagePreview = document.getElementById('image-preview');
    const btnClearImage = document.getElementById('btn-clear-image');
    const btnStartScan = document.getElementById('btn-start-scan');
    const uploadForm = document.getElementById('image-upload-form');
    
    const scanResultPlaceholder = document.getElementById('scan-result-placeholder');
    const scanLoader = document.getElementById('scan-loader');
    const scanDetailsContent = document.getElementById('scan-details-content');
    const scanModeBadge = document.getElementById('scan-mode-badge');
    
    const resItemName = document.getElementById('res-item-name');
    const resCategory = document.getElementById('res-category');
    const resRecyclable = document.getElementById('res-recyclable');
    const resRecyclableBox = document.getElementById('res-recyclable-box');
    const resInstructions = document.getElementById('res-instructions');
    const resImageRef = document.getElementById('res-image-ref');

    // Drag-and-drop handlers
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropZone.style.borderColor = 'var(--primary)';
            dropZone.style.background = 'rgba(16, 185, 129, 0.08)';
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropZone.style.borderColor = 'rgba(16, 185, 129, 0.25)';
            dropZone.style.background = 'rgba(0, 0, 0, 0.1)';
        }, false);
    });

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length) {
            handleSelectedFile(files[0]);
        }
    });

    dropZone.addEventListener('click', () => {
        fileInput.click();
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length) {
            handleSelectedFile(fileInput.files[0]);
        }
    });

    function handleSelectedFile(file) {
        if (!file.type.startsWith('image/')) {
            alert('Please select an image file (JPG, PNG, WEBP).');
            return;
        }
        
        const reader = new FileReader();
        reader.onload = (e) => {
            imagePreview.src = e.target.result;
            dropZone.classList.add('hidden');
            previewContainer.classList.remove('hidden');
            btnStartScan.removeAttribute('disabled');
        };
        reader.readAsDataURL(file);
    }

    btnClearImage.addEventListener('click', () => {
        fileInput.value = '';
        imagePreview.src = '#';
        previewContainer.classList.add('hidden');
        dropZone.classList.remove('hidden');
        btnStartScan.setAttribute('disabled', 'true');
    });

    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const files = fileInput.files;
        // Check dropzone files if fileInput is empty but image is present
        if (!files.length && previewContainer.classList.contains('hidden')) {
            alert('Please select an image file first.');
            return;
        }

        const formData = new FormData();
        if (files.length) {
            formData.append('image', files[0]);
        } else {
            // Drag and drop case: fetch data url from img src and send as blob
            const response = await fetch(imagePreview.src);
            const blob = await response.blob();
            formData.append('image', blob, 'dragged_item.png');
        }

        // Show loading state
        scanResultPlaceholder.classList.add('hidden');
        scanDetailsContent.classList.add('hidden');
        scanLoader.classList.remove('hidden');
        btnStartScan.setAttribute('disabled', 'true');
        scanModeBadge.textContent = 'Processing...';
        scanModeBadge.className = 'badge badge-warning';

        try {
            const res = await fetch('/api/scan', {
                method: 'POST',
                body: formData
            });

            if (!res.ok) {
                const errData = await res.json();
                throw new Error(errData.error || 'Server error during scan.');
            }

            const data = await res.json();
            
            // Populating UI
            resItemName.textContent = data.item_name;
            resCategory.textContent = data.category;
            
            // Set category tag styling
            const catLower = data.category.toLowerCase().replace(/\s+/g, '-');
            resCategory.className = 'detail-category-tag';
            resCategory.style.backgroundColor = `rgba(var(--cat-${catLower}-rgb, 16, 185, 129), 0.1)`;
            
            resRecyclable.textContent = data.recyclable;
            
            // Set recyclability box styling
            resRecyclableBox.className = 'detail-recyclability';
            if (data.recyclable.toLowerCase() === 'yes') {
                resRecyclableBox.style.color = 'var(--primary)';
                resRecyclableBox.style.borderColor = 'rgba(16, 185, 129, 0.2)';
                resRecyclableBox.style.backgroundColor = 'rgba(16, 185, 129, 0.05)';
                resRecyclableBox.querySelector('i').className = 'fa-solid fa-circle-check';
            } else if (data.recyclable.toLowerCase() === 'no') {
                resRecyclableBox.style.color = 'var(--cat-ewaste)';
                resRecyclableBox.style.borderColor = 'rgba(239, 68, 68, 0.2)';
                resRecyclableBox.style.backgroundColor = 'rgba(239, 68, 68, 0.05)';
                resRecyclableBox.querySelector('i').className = 'fa-solid fa-circle-xmark';
            } else {
                resRecyclableBox.style.color = 'var(--accent)';
                resRecyclableBox.style.borderColor = 'rgba(6, 182, 212, 0.2)';
                resRecyclableBox.style.backgroundColor = 'rgba(6, 182, 212, 0.05)';
                resRecyclableBox.querySelector('i').className = 'fa-solid fa-triangle-exclamation';
            }

            resInstructions.innerHTML = parseMarkdown(data.instructions);
            resImageRef.src = data.image_url;

            // Toggle badges
            if (data.is_demo) {
                scanModeBadge.textContent = 'Demo Prediction';
                scanModeBadge.className = 'badge-demo';
            } else {
                scanModeBadge.textContent = 'AI Classified';
                scanModeBadge.className = 'badge-live';
            }

            // Reveal result
            scanLoader.classList.add('hidden');
            scanDetailsContent.classList.remove('hidden');
            
            // Re-enable button
            btnStartScan.removeAttribute('disabled');
        } catch (error) {
            console.error('Scan failed:', error);
            alert(`Scan Error: ${error.message}`);
            scanLoader.classList.add('hidden');
            scanResultPlaceholder.classList.remove('hidden');
            btnStartScan.removeAttribute('disabled');
            scanModeBadge.textContent = 'Failed';
            scanModeBadge.className = 'badge badge-danger';
        }
    });

    // ----------------------------------------------------
    // RAG CHATBOT CONTROLLER
    // ----------------------------------------------------
    const chatForm = document.getElementById('chat-form');
    const chatInputText = document.getElementById('chat-input-text');
    const chatMessagesBox = document.getElementById('chat-messages-box');
    const clearChatBtn = document.getElementById('clear-chat-btn');
    
    function scrollChatToBottom() {
        chatMessagesBox.scrollTop = chatMessagesBox.scrollHeight;
    }

    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const messageText = chatInputText.value.trim();
        if (!messageText) return;

        // Render User message
        appendChatMessage(messageText, 'user-msg');
        chatInputText.value = '';
        scrollChatToBottom();

        // Render typing loader bubble
        const loaderId = appendChatLoader();
        scrollChatToBottom();

        try {
            const res = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ message: messageText })
            });

            if (!res.ok) {
                throw new Error('API server returned error.');
            }

            const data = await res.json();
            
            // Remove typing indicator and append bot reply
            removeChatLoader(loaderId);
            appendChatMessage(data.response, 'bot-msg');
            
            // Update API Status Badge
            const statusBadge = document.getElementById('api-status-badge');
            if (data.is_demo) {
                statusBadge.textContent = 'Demo Mode';
                statusBadge.className = 'badge-demo';
            } else {
                statusBadge.textContent = 'Live AI';
                statusBadge.className = 'badge-live';
            }
        } catch (error) {
            console.error('Chat API Error:', error);
            removeChatLoader(loaderId);
            appendChatMessage('⚠️ Network Error: Could not connect to the RAG service. Verify server status.', 'system-msg');
        }
        scrollChatToBottom();
    });

    function appendChatMessage(text, className) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${className}`;
        msgDiv.innerHTML = `<div class="msg-content">${parseMarkdown(text)}</div>`;
        chatMessagesBox.appendChild(msgDiv);
    }

    function appendChatLoader() {
        const id = 'loader-' + Date.now();
        const loaderDiv = document.createElement('div');
        loaderDiv.className = 'message loading-msg';
        loaderDiv.id = id;
        loaderDiv.innerHTML = `
            <div class="dot-typing">
                <span></span>
                <span></span>
                <span></span>
            </div>
            <span>Assistant is typing...</span>
        `;
        chatMessagesBox.appendChild(loaderDiv);
        return id;
    }

    function removeChatLoader(id) {
        const loader = document.getElementById(id);
        if (loader) {
            loader.remove();
        }
    }

    clearChatBtn.addEventListener('click', () => {
        chatMessagesBox.innerHTML = `
            <div class="message system-msg">
                <div class="msg-content">
                    <p>Chat history cleared. 🌿 Ask me new questions about recycling, e-waste, or SDG 12!</p>
                </div>
            </div>
        `;
    });

    // ----------------------------------------------------
    // SYSTEM SETTINGS CONTROLLER (DATABASE MANAGEMENT)
    // ----------------------------------------------------
    const btnRebuildDb = document.getElementById('btn-rebuild-db');
    const rebuildDbSpinner = document.getElementById('rebuild-db-spinner');
    const dbStatusText = document.getElementById('db-status-text');
    
    btnRebuildDb.addEventListener('click', async () => {
        if (!confirm('Rebuilding the database will re-index all text guides inside the knowledge_base folder. Do you want to proceed?')) {
            return;
        }

        btnRebuildDb.setAttribute('disabled', 'true');
        rebuildDbSpinner.classList.remove('hidden');
        dbStatusText.textContent = 'Rebuilding Chroma search vectors...';
        dbStatusText.parentElement.querySelector('.status-dot').className = 'status-dot orange';

        try {
            const res = await fetch('/api/setup_db', { method: 'POST' });
            const data = await res.json();
            
            if (res.ok && data.status === 'success') {
                dbStatusText.textContent = 'Vector database rebuilt and ready!';
                dbStatusText.parentElement.querySelector('.status-dot').className = 'status-dot green';
                alert('Success: Vector database rebuilt successfully!');
            } else {
                throw new Error(data.message || 'Database compile failed.');
            }
        } catch (error) {
            console.error('DB Rebuild Error:', error);
            dbStatusText.textContent = `Error: ${error.message}`;
            dbStatusText.parentElement.querySelector('.status-dot').className = 'status-dot orange';
            alert(`DB Rebuild Failed: ${error.message}`);
        } finally {
            btnRebuildDb.removeAttribute('disabled');
            rebuildDbSpinner.classList.add('hidden');
        }
    });

    // ----------------------------------------------------
    // DASHBOARD DATA FETCH & POPULATE
    // ----------------------------------------------------
    const scansTableBody = document.getElementById('scans-log-body');
    const statTotalScans = document.getElementById('stat-total-scans');
    const statRecycleRate = document.getElementById('stat-recycle-rate');
    const statRagQueries = document.getElementById('stat-rag-queries');

    async function loadDashboardData() {
        try {
            const res = await fetch('/api/history');
            if (!res.ok) throw new Error('Could not fetch history data.');
            
            const data = await res.json();
            
            // Set statistics metrics
            const totalScans = data.scans.length;
            statTotalScans.textContent = totalScans;
            statRagQueries.textContent = data.chats.length;
            
            // Calculate Recyclability percentage
            let recyclableCount = 0;
            data.scans.forEach(item => {
                const recVal = item.recyclable.toLowerCase();
                if (recVal === 'yes' || recVal.includes('compost')) {
                    recyclableCount++;
                }
            });
            const rate = totalScans > 0 ? Math.round((recyclableCount / totalScans) * 100) : 0;
            statRecycleRate.textContent = `${rate}%`;

            // Populate table log
            scansTableBody.innerHTML = '';
            if (data.scans.length === 0) {
                scansTableBody.innerHTML = `
                    <tr>
                        <td colspan="5" class="table-placeholder">No scans logged yet. Go to Material Scanner to classify items.</td>
                    </tr>
                `;
            } else {
                data.scans.forEach(scan => {
                    const row = document.createElement('tr');
                    
                    // Format category tag
                    const catClean = scan.category.toLowerCase().replace(/\s+/g, '-');
                    const catBadge = `<span class="badge-category badge-cat-${catClean}">${scan.category}</span>`;
                    
                    // Format recyclability badge
                    let recClass = 'badge-rec-yes';
                    const recVal = scan.recyclable.toLowerCase();
                    if (recVal === 'no') recClass = 'badge-rec-no';
                    else if (recVal.includes('special') || recVal.includes('collection')) recClass = 'badge-rec-special';
                    
                    const recBadge = `<span class="badge-recyclable ${recClass}">${scan.recyclable}</span>`;
                    
                    row.innerHTML = `
                        <td>${scan.timestamp}</td>
                        <td><strong>${scan.item_name}</strong></td>
                        <td>${catBadge}</td>
                        <td>${recBadge}</td>
                        <td>
                            <button class="btn btn-secondary btn-view-scan" data-id="${scan.id}" style="padding: 4px 10px; font-size: 11px;">
                                View
                            </button>
                        </td>
                    `;
                    
                    // Add details click handler
                    row.querySelector('.btn-view-scan').addEventListener('click', () => {
                        // Switch to scanner tab and show result details
                        switchTab('scanner');
                        resItemName.textContent = scan.item_name;
                        resCategory.textContent = scan.category;
                        resCategory.className = 'detail-category-tag';
                        
                        resRecyclable.textContent = scan.recyclable;
                        resRecyclableBox.className = 'detail-recyclability';
                        
                        if (recVal === 'yes') {
                            resRecyclableBox.style.color = 'var(--primary)';
                            resRecyclableBox.style.borderColor = 'rgba(16, 185, 129, 0.2)';
                            resRecyclableBox.style.backgroundColor = 'rgba(16, 185, 129, 0.05)';
                        } else if (recVal === 'no') {
                            resRecyclableBox.style.color = 'var(--cat-ewaste)';
                            resRecyclableBox.style.borderColor = 'rgba(239, 68, 68, 0.2)';
                            resRecyclableBox.style.backgroundColor = 'rgba(239, 68, 68, 0.05)';
                        } else {
                            resRecyclableBox.style.color = 'var(--accent)';
                            resRecyclableBox.style.borderColor = 'rgba(6, 182, 212, 0.2)';
                            resRecyclableBox.style.backgroundColor = 'rgba(6, 182, 212, 0.05)';
                        }

                        resInstructions.innerHTML = parseMarkdown(scan.instructions);
                        
                        // Reference is not available for historical database entries, hide image
                        document.querySelector('.img-result-container').classList.add('hidden');
                        
                        scanResultPlaceholder.classList.add('hidden');
                        scanLoader.classList.add('hidden');
                        scanDetailsContent.classList.remove('hidden');
                        scanModeBadge.textContent = 'Log View';
                        scanModeBadge.className = 'badge-demo';
                    });

                    scansTableBody.appendChild(row);
                });
            }
        } catch (error) {
            console.error('Error loading dashboard:', error);
        }
    }

    // Quick Eco Tip click handler
    const quickCompostBtn = document.getElementById('quick-compost-btn');
    const ecoTips = [
        "Empty water and soda bottles completely before recycling. Liquid residue can contaminate sorting machinery and paper waste.",
        "Rechargeable lithium-ion batteries are volatile. Insulate the terminals with tape before drop-off at collection stations.",
        "Greasy pizza boxes cannot be recycled because the oil damages the fibers. Clean, dry cardboard boxes are highly recyclable.",
        "Did you know? UN SDG Target 12.3 aims to halve global food waste by 2030. Composting organic scrap is a key step.",
        "Refuse single-use plastic cups, straws, and cutlery. This represents Target 12.5 (waste prevention) in action!",
        "Glass bottles melt at different temperatures than windows or Pyrex kitchen dishes. Keep bottles separate from other glass items.",
        "Clean aluminium cans can be recycled indefinitely without losing quality. Rinse them and drop them in the metal bin!"
    ];

    quickCompostBtn.addEventListener('click', () => {
        const randIndex = Math.floor(Math.random() * ecoTips.length);
        alert(`🌿 Eco Tip:\n\n${ecoTips[randIndex]}`);
    });

    // ----------------------------------------------------
    // INITIALIZATION
    // ----------------------------------------------------
    // Initial fetch of statistics
    loadDashboardData();
    
    // Check key and database status on startup and update UI badges
    function updateStatusBadge() {
        fetch('/api/status')
            .then(res => res.json())
            .then(data => {
                const statusBadge = document.getElementById('api-status-badge');
                if (data.has_groq || data.has_gemini) {
                    statusBadge.textContent = 'Live AI';
                    statusBadge.className = 'badge-live';
                } else {
                    statusBadge.textContent = 'Demo Mode';
                    statusBadge.className = 'badge-demo';
                }
                
                // Update settings page DB indicators
                const dbStatusText = document.getElementById('db-status-text');
                if (dbStatusText) {
                    dbStatusText.textContent = `Connected to active ${data.db_type} database.`;
                    dbStatusText.parentElement.querySelector('.status-dot').className = 'status-dot green';
                }
            })
            .catch(e => console.error("Init status check failed", e));
    }
    
    updateStatusBadge();
});
