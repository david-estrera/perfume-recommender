// Auto-detect API URL based on environment
const API_BASE_URL = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
    ? 'http://localhost:8000'
    : 'https://perfume-recommender-atvi.onrender.com';

// Perfume dropdown state
let allPerfumes = [];
let selectedPerfume = null;
let searchTimeout = null;

// Initialize dropdown on page load
document.addEventListener('DOMContentLoaded', async () => {
    await loadPerfumes();
    setupDropdown();
    setupCollectionDropdown();
});

// Load all perfumes for dropdown
async function loadPerfumes() {
    try {
        const response = await fetch(`${API_BASE_URL}/perfumes`);
        if (response.ok) {
            const data = await response.json();
            allPerfumes = data.perfumes || [];
        }
    } catch (error) {
        console.error('Error loading perfumes:', error);
    }
}

// Setup dropdown functionality
function setupDropdown() {
    const searchInput = document.getElementById('perfume-search');
    const dropdown = document.getElementById('perfume-dropdown');
    
    if (!searchInput || !dropdown) return;
    
    // Handle search input
    searchInput.addEventListener('input', (e) => {
        const query = e.target.value.trim();
        
        // Clear previous timeout
        if (searchTimeout) {
            clearTimeout(searchTimeout);
        }
        
        // Debounce search
        searchTimeout = setTimeout(() => {
            filterDropdown(query);
        }, 300);
    });
    
    // Handle focus
    searchInput.addEventListener('focus', () => {
        if (searchInput.value.trim()) {
            filterDropdown(searchInput.value.trim());
        }
    });
    
    // Close dropdown when clicking outside
    document.addEventListener('click', (e) => {
        if (!searchInput.contains(e.target) && !dropdown.contains(e.target)) {
            dropdown.style.display = 'none';
        }
    });
}

// Filter dropdown based on search query
function filterDropdown(query) {
    const dropdown = document.getElementById('perfume-dropdown');
    const searchInput = document.getElementById('perfume-search');
    
    if (!query) {
        dropdown.style.display = 'none';
        selectedPerfume = null;
        return;
    }
    
    const queryLower = query.toLowerCase();
    const filtered = allPerfumes.filter(p => 
        p.name.toLowerCase().includes(queryLower) || 
        p.brand.toLowerCase().includes(queryLower)
    ).slice(0, 10); // Limit to 10 results
    
    if (filtered.length === 0) {
        dropdown.innerHTML = '<div class="dropdown-item">No fragrances found</div>';
        dropdown.style.display = 'block';
        selectedPerfume = null;
        return;
    }
    
    dropdown.innerHTML = filtered.map(perfume => `
        <div class="dropdown-item" data-id="${perfume.id}" data-name="${escapeHtml(perfume.name)}" data-brand="${escapeHtml(perfume.brand)}">
            <strong>${escapeHtml(perfume.name)}</strong> - ${escapeHtml(perfume.brand)}
        </div>
    `).join('');
    
    dropdown.style.display = 'block';
    
    // Add click handlers
    dropdown.querySelectorAll('.dropdown-item').forEach(item => {
        item.addEventListener('click', () => {
            const id = parseInt(item.dataset.id);
            const name = item.dataset.name;
            const brand = item.dataset.brand;
            
            selectedPerfume = { id, name, brand };
            searchInput.value = `${name} by ${brand}`;
            dropdown.style.display = 'none';
            
            // Clear textarea
            document.getElementById('scent-input').value = '';
        });
    });
}

// Setup collection dropdown for adding fragrances
function setupCollectionDropdown() {
    const searchInput = document.getElementById('collection-search');
    const dropdown = document.getElementById('collection-dropdown');
    
    if (!searchInput || !dropdown) return;
    
    let collectionSearchTimeout = null;
    
    // Handle search input
    searchInput.addEventListener('input', (e) => {
        const query = e.target.value.trim();
        
        // Clear previous timeout
        if (collectionSearchTimeout) {
            clearTimeout(collectionSearchTimeout);
        }
        
        // Debounce search
        collectionSearchTimeout = setTimeout(() => {
            filterCollectionDropdown(query);
        }, 300);
    });
    
    // Handle focus
    searchInput.addEventListener('focus', () => {
        if (searchInput.value.trim()) {
            filterCollectionDropdown(searchInput.value.trim());
        }
    });
    
    // Close dropdown when clicking outside
    document.addEventListener('click', (e) => {
        if (!searchInput.contains(e.target) && !dropdown.contains(e.target)) {
            dropdown.style.display = 'none';
        }
    });
}

// Filter collection dropdown based on search query
function filterCollectionDropdown(query) {
    const dropdown = document.getElementById('collection-dropdown');
    const searchInput = document.getElementById('collection-search');
    
    if (!query) {
        dropdown.style.display = 'none';
        return;
    }
    
    const queryLower = query.toLowerCase();
    const filtered = allPerfumes.filter(p => 
        p.name.toLowerCase().includes(queryLower) || 
        p.brand.toLowerCase().includes(queryLower)
    ).slice(0, 10); // Limit to 10 results
    
    if (filtered.length === 0) {
        dropdown.innerHTML = '<div class="dropdown-item">No fragrances found</div>';
        dropdown.style.display = 'block';
        return;
    }
    
    dropdown.innerHTML = filtered.map(perfume => `
        <div class="dropdown-item collection-add-item" data-id="${perfume.id}" data-name="${escapeHtml(perfume.name)}" data-brand="${escapeHtml(perfume.brand)}">
            <strong>${escapeHtml(perfume.name)}</strong> - ${escapeHtml(perfume.brand)}
            <span class="add-icon">+ Add</span>
        </div>
    `).join('');
    
    dropdown.style.display = 'block';
    
    // Add click handlers to add to collection
    dropdown.querySelectorAll('.dropdown-item').forEach(item => {
        item.addEventListener('click', async () => {
            const id = parseInt(item.dataset.id);
            const name = item.dataset.name;
            const brand = item.dataset.brand;
            
            // Add to collection
            try {
                const response = await fetch(`${API_BASE_URL}/collection`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ perfume_id: id })
                });
                
                if (response.ok) {
                    // Clear search and reload collection
                    searchInput.value = '';
                    dropdown.style.display = 'none';
                    loadCollection();
                    
                    // Show success feedback
                    item.innerHTML = `<strong>${escapeHtml(name)}</strong> - ${escapeHtml(brand)} <span style="color: var(--success-color);">✓ Added!</span>`;
                    setTimeout(() => {
                        dropdown.style.display = 'none';
                    }, 1000);
                }
            } catch (error) {
                console.error('Error adding to collection:', error);
                alert('Failed to add to collection. Please try again.');
            }
        });
    });
}

// Tab switching
document.querySelectorAll('.tab-button').forEach(button => {
    button.addEventListener('click', () => {
        const tabName = button.dataset.tab;
        switchTab(tabName);
    });
});

function switchTab(tabName) {
    // Update buttons
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
    
    // Update content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(`${tabName}-tab`).classList.add('active');
    
    // Load collection if switching to collection tab
    if (tabName === 'collection') {
        loadCollection();
    }
}

// Text-based recommendation
document.getElementById('search-text-btn').addEventListener('click', async () => {
    const textQuery = document.getElementById('scent-input').value.trim();
    const filterCollection = document.getElementById('filter-collection-text').checked;
    
    // Use selected perfume for "find similar" or text query for description search
    if (selectedPerfume) {
        // Use similar endpoint for finding fragrances like the selected one
        await searchSimilar(selectedPerfume.id, filterCollection);
        selectedPerfume = null;
        document.getElementById('perfume-search').value = '';
    } else if (textQuery) {
        await searchByText(textQuery, filterCollection);
    } else {
        showError('text-results', 'Please enter a scent description or select a fragrance');
        return;
    }
});

// Image upload
const imageInput = document.getElementById('image-input');
const imageUploadArea = document.getElementById('image-upload-area');
const imagePreview = document.getElementById('image-preview');
const uploadPlaceholder = imageUploadArea.querySelector('.upload-placeholder');

imageUploadArea.addEventListener('click', () => {
    imageInput.click();
});

imageInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = (event) => {
            imagePreview.src = event.target.result;
            imagePreview.style.display = 'block';
            uploadPlaceholder.style.display = 'none';
            document.getElementById('search-image-btn').disabled = false;
        };
        reader.readAsDataURL(file);
    }
});

// Image-based recommendation
document.getElementById('search-image-btn').addEventListener('click', async () => {
    const file = imageInput.files[0];
    const filterCollection = document.getElementById('filter-collection-image').checked;
    
    if (!file) {
        showError('image-results', 'Please upload an image');
        return;
    }
    
    await searchByImage(file, filterCollection);
});

async function searchByText(query, filterCollection) {
    const resultsDiv = document.getElementById('text-results');
    resultsDiv.innerHTML = '<div class="loading">Searching...</div>';
    
    try {
        const response = await fetch(`${API_BASE_URL}/recommend/text`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                query: query,
                limit: 20,
                filter_collection: filterCollection
            })
        });
        
        if (!response.ok) {
            throw new Error('Failed to get recommendations');
        }
        
        const data = await response.json();
        displayResults('text-results', data.recommendations, filterCollection);
    } catch (error) {
        showError('text-results', `Error: ${error.message}`);
    }
}

async function searchSimilar(perfumeId, filterCollection) {
    const resultsDiv = document.getElementById('text-results');
    resultsDiv.innerHTML = '<div class="loading">Finding similar fragrances...</div>';
    
    try {
        const url = new URL(`${API_BASE_URL}/recommend/similar/${perfumeId}`);
        url.searchParams.append('limit', '10');
        url.searchParams.append('filter_collection', filterCollection);
        
        const response = await fetch(url);
        
        if (!response.ok) {
            throw new Error('Failed to get recommendations');
        }
        
        const data = await response.json();
        
        // Show source perfume info
        if (data.source_perfume) {
            const sourceInfo = document.createElement('div');
            sourceInfo.className = 'source-perfume-info';
            sourceInfo.innerHTML = `
                <div class="source-label">Fragrances similar to:</div>
                <div class="source-name">${escapeHtml(data.source_perfume.name)}</div>
                <div class="source-brand">${escapeHtml(data.source_perfume.brand)}</div>
            `;
            resultsDiv.innerHTML = '';
            resultsDiv.appendChild(sourceInfo);
        } else {
            resultsDiv.innerHTML = '';
        }
        
        displayResults('text-results', data.recommendations, filterCollection, true);
    } catch (error) {
        showError('text-results', `Error: ${error.message}`);
    }
}

async function searchByImage(file, filterCollection) {
    const resultsDiv = document.getElementById('image-results');
    const occasionDisplay = document.getElementById('occasion-display');
    resultsDiv.innerHTML = '<div class="loading">Analyzing image...</div>';
    occasionDisplay.style.display = 'none';
    
    try {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('limit', '20');
        formData.append('filter_collection', filterCollection);
        
        const response = await fetch(`${API_BASE_URL}/recommend/image`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error('Failed to get recommendations');
        }
        
        const data = await response.json();
        
        // Display occasion if available
        if (data.occasion) {
            displayOccasion(data.occasion, data.occasion_confidence, data.occasion_probabilities);
        }
        
        displayResults('image-results', data.recommendations, filterCollection);
    } catch (error) {
        showError('image-results', `Error: ${error.message}`);
    }
}

function displayOccasion(occasion, confidence, probabilities) {
    const occasionDisplay = document.getElementById('occasion-display');
    if (!occasionDisplay) return;
    
    const confidencePercent = (confidence * 100).toFixed(1);
    const occasionCapitalized = occasion.charAt(0).toUpperCase() + occasion.slice(1);
    
    let probabilitiesHtml = '';
    if (probabilities) {
        const sortedProbs = Object.entries(probabilities)
            .sort((a, b) => b[1] - a[1])
            .map(([name, prob]) => {
                const nameCapitalized = name.charAt(0).toUpperCase() + name.slice(1);
                const probPercent = (prob * 100).toFixed(1);
                return `<span class="occasion-prob">${nameCapitalized}: ${probPercent}%</span>`;
            })
            .join('');
        probabilitiesHtml = `<div class="occasion-probabilities">${sortedProbs}</div>`;
    }
    
    occasionDisplay.innerHTML = `
        <div class="occasion-badge">
            <span class="occasion-label">Detected Occasion:</span>
            <span class="occasion-value">${occasionCapitalized}</span>
            <span class="occasion-confidence">(${confidencePercent}% confidence)</span>
        </div>
        ${probabilitiesHtml}
    `;
    occasionDisplay.style.display = 'block';
}

function displayResults(containerId, recommendations, filterCollection, appendMode = false) {
    const container = document.getElementById(containerId);
    
    if (!recommendations || recommendations.length === 0) {
        if (!appendMode) {
            container.innerHTML = `
                <div class="empty-state">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"></circle>
                        <line x1="12" y1="8" x2="12" y2="12"></line>
                        <line x1="12" y1="16" x2="12.01" y2="16"></line>
                    </svg>
                    <h3>No recommendations found</h3>
                    <p>Try adjusting your search or ${filterCollection ? 'add more perfumes to your collection' : 'upload a different image'}</p>
                </div>
            `;
        }
        return;
    }
    
    const grid = document.createElement('div');
    grid.className = 'results-grid';
    
    // If not append mode, clear the container
    if (!appendMode) {
        container.innerHTML = '';
    }
    
    recommendations.forEach(perfume => {
        const card = createPerfumeCard(perfume);
        grid.appendChild(card);
    });
    
    container.innerHTML = '';
    container.appendChild(grid);
}

function createPerfumeCard(perfume) {
    const card = document.createElement('div');
    card.className = 'perfume-card';
    card.dataset.perfumeId = perfume.id;
    
    const inCollection = perfume.in_collection || false;
    const collectionIcon = inCollection 
        ? '<path d="M20 6L9 17l-5-5"/>'
        : '<path d="M19 13h-6V7h-2v6H5v-2H3v4h6v6h2v-6h6v-2z"/>';
    
    const accords = perfume.accords || [];
    const accordTags = accords.map(accord => 
        `<span class="accord-tag">${accord}</span>`
    ).join('');
    
    const rating = perfume.rating_value ? parseFloat(perfume.rating_value.replace(',', '.')) : null;
    const ratingDisplay = rating ? `<div class="rating">Rating: ${rating.toFixed(2)} / 5.0 (${perfume.rating_count || 0} reviews)</div>` : '';
    
    const matchScore = perfume.match_score ? `<div class="match-score">Match: ${perfume.match_score}</div>` : '';
    
    // Add image if available
    const imageHtml = perfume.image_url ? `
        <div class="perfume-image-container">
            <img src="${escapeHtml(perfume.image_url)}" 
                 alt="${escapeHtml(perfume.name)}" 
                 class="perfume-image"
                 data-perfume-id="${perfume.id}"
                 onerror="handleImageError(this, ${perfume.id})">
            <div class="perfume-image-placeholder" style="display: none;">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
                    <circle cx="8.5" cy="8.5" r="1.5"></circle>
                    <polyline points="21 15 16 10 5 21"></polyline>
                </svg>
            </div>
        </div>
    ` : '';
    
    card.innerHTML = `
        ${matchScore}
        ${imageHtml}
        <div class="perfume-card-header">
            <div>
                <div class="perfume-name">${escapeHtml(perfume.name)}</div>
                <div class="perfume-brand">${escapeHtml(perfume.brand)}</div>
            </div>
            <button class="collection-btn ${inCollection ? 'in-collection' : ''}" 
                    onclick="toggleCollection(${perfume.id}, this)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    ${collectionIcon}
                </svg>
            </button>
        </div>
        <div class="perfume-info">
            ${perfume.gender ? `<div class="info-row"><span class="info-label">Gender:</span><span class="info-value">${escapeHtml(perfume.gender)}</span></div>` : ''}
            ${perfume.country ? `<div class="info-row"><span class="info-label">Country:</span><span class="info-value">${escapeHtml(perfume.country)}</span></div>` : ''}
            ${perfume.year ? `<div class="info-row"><span class="info-label">Year:</span><span class="info-value">${escapeHtml(perfume.year)}</span></div>` : ''}
            ${perfume.top_notes ? `<div class="info-row"><span class="info-label">Top Notes:</span><span class="info-value">${escapeHtml(perfume.top_notes)}</span></div>` : ''}
            ${perfume.middle_notes ? `<div class="info-row"><span class="info-label">Middle Notes:</span><span class="info-value">${escapeHtml(perfume.middle_notes)}</span></div>` : ''}
            ${perfume.base_notes ? `<div class="info-row"><span class="info-label">Base Notes:</span><span class="info-value">${escapeHtml(perfume.base_notes)}</span></div>` : ''}
        </div>
        ${accordTags ? `<div class="accords">${accordTags}</div>` : ''}
        ${ratingDisplay}
    `;
    
    return card;
}

async function toggleCollection(perfumeId, button) {
    const isInCollection = button.classList.contains('in-collection');
    
    try {
        if (isInCollection) {
            // Remove from collection
            const response = await fetch(`${API_BASE_URL}/collection/${perfumeId}`, {
                method: 'DELETE'
            });
            
            if (response.ok) {
                button.classList.remove('in-collection');
                button.querySelector('svg').innerHTML = '<path d="M19 13h-6V7h-2v6H5v-2H3v4h6v6h2v-6h6v-2z"/>';
            }
        } else {
            // Add to collection
            const response = await fetch(`${API_BASE_URL}/collection`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ perfume_id: perfumeId })
            });
            
            if (response.ok) {
                button.classList.add('in-collection');
                button.querySelector('svg').innerHTML = '<path d="M20 6L9 17l-5-5"/>';
            }
        }
        
        // Update collection count if on collection tab
        if (document.getElementById('collection-tab').classList.contains('active')) {
            loadCollection();
        }
    } catch (error) {
        console.error('Error toggling collection:', error);
        alert('Failed to update collection. Please try again.');
    }
}

async function loadCollection() {
    const resultsDiv = document.getElementById('collection-results');
    resultsDiv.innerHTML = '<div class="loading">Loading collection...</div>';
    
    try {
        const response = await fetch(`${API_BASE_URL}/collection`);
        
        if (!response.ok) {
            throw new Error('Failed to load collection');
        }
        
        const data = await response.json();
        document.getElementById('collection-count').textContent = `${data.count} perfume${data.count !== 1 ? 's' : ''}`;
        
        if (data.perfumes.length === 0) {
            resultsDiv.innerHTML = `
                <div class="empty-state">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M20 6L9 17l-5-5"/>
                    </svg>
                    <h3>Your collection is empty</h3>
                    <p>Start adding perfumes from recommendations to build your collection</p>
                </div>
            `;
        } else {
            displayResults('collection-results', data.perfumes, false);
        }
    } catch (error) {
        showError('collection-results', `Error: ${error.message}`);
    }
}

function showError(containerId, message) {
    const container = document.getElementById(containerId);
    container.innerHTML = `<div class="error">${escapeHtml(message)}</div>`;
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Handle image loading errors - try to fetch real image from URL
async function handleImageError(imgElement, perfumeId) {
    // Hide the broken image
    imgElement.style.display = 'none';
    
    // Show placeholder
    const placeholder = imgElement.nextElementSibling;
    if (placeholder) {
        placeholder.style.display = 'flex';
    }
    
    // Try to fetch the real image from the Fragrantica page
    try {
        const response = await fetch(`${API_BASE_URL}/perfumes/${perfumeId}/refresh-image`, {
            method: 'POST'
        });
        
        if (response.ok) {
            const data = await response.json();
            if (data.image_url && data.image_url !== imgElement.src) {
                // Try loading the fetched image
                const newImg = new Image();
                newImg.onload = () => {
                    imgElement.src = data.image_url;
                    imgElement.style.display = 'block';
                    if (placeholder) {
                        placeholder.style.display = 'none';
                    }
                };
                newImg.onerror = () => {
                    // If fetched image also fails, keep placeholder
                };
                newImg.src = data.image_url;
            }
        }
    } catch (error) {
        // If fetch fails, just keep the placeholder
        console.error('Error refreshing image:', error);
    }
}

// Make functions available globally
window.toggleCollection = toggleCollection;
window.handleImageError = handleImageError;
