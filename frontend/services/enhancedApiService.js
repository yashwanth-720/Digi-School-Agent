// ===========================
// Enhanced API Configuration
// ===========================
const API_CONFIG = {
    baseURL: (typeof window !== "undefined" && window.location && window.location.origin && window.location.origin.startsWith("http")) 
        ? window.location.origin 
        : "http://localhost:8090",
    headers: {
        "Content-Type": "application/json",
    },
    timeout: 30000, // 30 seconds
    retryAttempts: 3,
    retryDelay: 1000, // 1 second
};

// ===========================
// Request Queue for Rate Limiting
// ===========================
class RequestQueue {
    constructor(maxConcurrent = 5) {
        this.queue = [];
        this.running = 0;
        this.maxConcurrent = maxConcurrent;
    }

    async add(fn) {
        while (this.running >= this.maxConcurrent) {
            await new Promise(resolve => setTimeout(resolve, 100));
        }
        
        this.running++;
        try {
            return await fn();
        } finally {
            this.running--;
        }
    }
}

const requestQueue = new RequestQueue(5);

// ===========================
// Helper Functions
// ===========================

const buildURL = (endpoint) => `${API_CONFIG.baseURL}${endpoint}`;

const GET_CACHE = {};
const CACHE_TTL = 30000; // cache TTL in ms

function invalidateGetCache() {
    for (const key of Object.keys(GET_CACHE)) {
        delete GET_CACHE[key];
    }
}


const handleResponse = async (response) => {
    if (!response.ok) {
        const errorText = await response.text().catch(() => "Unknown error");
        
        // Handle specific error codes
        if (response.status === 429) {
            throw new Error("Too many requests. Please slow down.");
        } else if (response.status === 401) {
            throw new Error("Unauthorized. Please log in again.");
        } else if (response.status === 403) {
            throw new Error("Forbidden. You don't have permission.");
        } else if (response.status === 404) {
            throw new Error("Resource not found.");
        } else if (response.status >= 500) {
            throw new Error("Server error. Please try again later.");
        }
        
        throw new Error(errorText || `HTTP error ${response.status}`);
    }
    
    const contentType = response.headers.get("content-type");
    if (contentType && contentType.includes("application/json")) {
        return response.json();
    }
    return response.text();
};

// ===========================
// Enhanced API Service Class
// ===========================
class ApiService {
    // ---------- Request with Retry ----------
    static async requestWithRetry(fn, attempts = API_CONFIG.retryAttempts) {
        for (let i = 0; i < attempts; i++) {
            try {
                return await requestQueue.add(fn);
            } catch (error) {
                if (i === attempts - 1) throw error;
                
                // Don't retry on client errors (4xx)
                if (error.message.includes("400") || 
                    error.message.includes("401") || 
                    error.message.includes("403") ||
                    error.message.includes("404")) {
                    throw error;
                }
                
                // Exponential backoff
                const delay = API_CONFIG.retryDelay * Math.pow(2, i);
                console.log(`Retry attempt ${i + 1}/${attempts} after ${delay}ms`);
                await sleep(delay);
            }
        }
    }

    // ---------- GET ----------
    static async get(endpoint, params = {}) {
        const query = new URLSearchParams(params).toString();
        const url = `${buildURL(endpoint)}${query ? `?${query}` : ""}`;

        // Apply caching for specific endpoints
        if (endpoint.startsWith('/schools/') && (endpoint === '/schools/' || endpoint === '/schools/analytics/dashboard')) {
            const cached = GET_CACHE[url];
            const now = Date.now();
            if (cached && (now - cached.timestamp) < CACHE_TTL) {
                return cached.data;
            }
        }

        return this.requestWithRetry(async () => {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), API_CONFIG.timeout);
            
            try {
                const response = await fetch(url, {
                    method: "GET",
                    headers: API_CONFIG.headers,
                    signal: controller.signal,
                });
                const result = await handleResponse(response);
                // Store in cache if applicable
                if (endpoint.startsWith('/schools/') && (endpoint === '/schools/' || endpoint === '/schools/analytics/dashboard')) {
                    GET_CACHE[url] = { timestamp: Date.now(), data: result };
                }
                return result;
            } finally {
                clearTimeout(timeoutId);
            }
        });
    }

    // ---------- POST ----------
    static async post(endpoint, data = {}) {
        return this.requestWithRetry(async () => {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), API_CONFIG.timeout);
            
            try {
                const response = await fetch(buildURL(endpoint), {
                    method: "POST",
                    headers: API_CONFIG.headers,
                    body: JSON.stringify(data),
                    signal: controller.signal,
                });
                const result = await handleResponse(response);
                invalidateGetCache();
                return result;
            } finally {
                clearTimeout(timeoutId);
            }
        });
    }

    // ---------- PUT ----------
    static async put(endpoint, data = {}) {
        return this.requestWithRetry(async () => {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), API_CONFIG.timeout);
            
            try {
                const response = await fetch(buildURL(endpoint), {
                    method: "PUT",
                    headers: API_CONFIG.headers,
                    body: JSON.stringify(data),
                    signal: controller.signal,
                });
                const result = await handleResponse(response);
                invalidateGetCache();
                return result;
            } finally {
                clearTimeout(timeoutId);
            }
        });
    }

    // ---------- DELETE ----------
    static async delete(endpoint) {
        return this.requestWithRetry(async () => {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), API_CONFIG.timeout);
            
            try {
                const response = await fetch(buildURL(endpoint), {
                    method: "DELETE",
                    headers: API_CONFIG.headers,
                    signal: controller.signal,
                });
                const result = await handleResponse(response);
                invalidateGetCache();
                return result;
            } finally {
                clearTimeout(timeoutId);
            }
        });
    }

    // ---------- HEADER MANAGEMENT ----------
    static setHeader(key, value) {
        API_CONFIG.headers[key] = value;
    }

    static removeHeader(key) {
        delete API_CONFIG.headers[key];
    }

    // ---------- POST WITH STREAM (Enhanced) ----------
    static async postWithStream(endpoint, data = {}, onChunk = null, options = {}) {
        const streamHeaders = {
            ...API_CONFIG.headers,
            Accept: "text/event-stream, application/json",
            ...options.headers,
        };

        const response = await fetch(buildURL(endpoint), {
            method: "POST",
            headers: streamHeaders,
            body: JSON.stringify(data),
        });

        if (!response.ok) {
            const errBody = await response.text().catch(() => null);
            throw new Error(`HTTP error! status: ${response.status} body: ${errBody}`);
        }

        if (!response.body) {
            throw new Error("ReadableStream not supported in this browser.");
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        try {
            while (true) {
                const { done, value } = await reader.read();
                if (done) {
                    if (buffer.trim() && onChunk) {
                        try {
                            const parsed = tryParseChunk(buffer);
                            if (parsed !== null) await onChunk(parsed);
                        } catch (e) {
                            console.warn("Error parsing final chunk:", e);
                        }
                    }
                    break;
                }

                buffer += decoder.decode(value, { stream: true });

                let newlineIndex;
                while ((newlineIndex = buffer.indexOf("\n")) !== -1) {
                    const line = buffer.slice(0, newlineIndex).trim();
                    buffer = buffer.slice(newlineIndex + 1);
                    if (!line) continue;

                    const processed = line.startsWith("data:")
                        ? line.replace(/^data:\s*/, "")
                        : line;

                    if (onChunk) {
                        try {
                            const parsed = tryParseChunk(processed);
                            if (parsed !== null) await onChunk(parsed);
                        } catch (e) {
                            console.warn("Error parsing chunk:", e);
                        }
                    }
                }
            }
        } finally {
            reader.releaseLock();
        }

        return { success: true };
    }

    // ---------- Batch Requests ----------
    static async batch(requests) {
        const results = await Promise.allSettled(
            requests.map(req => {
                const { method, endpoint, data } = req;
                switch (method.toUpperCase()) {
                    case 'GET': return this.get(endpoint, data);
                    case 'POST': return this.post(endpoint, data);
                    case 'PUT': return this.put(endpoint, data);
                    case 'DELETE': return this.delete(endpoint);
                    default: throw new Error(`Unsupported method: ${method}`);
                }
            })
        );

        return results.map((result, index) => ({
            request: requests[index],
            status: result.status,
            data: result.status === 'fulfilled' ? result.value : null,
            error: result.status === 'rejected' ? result.reason.message : null,
        }));
    }

    // ---------- Health Check ----------
    static async healthCheck() {
        try {
            const response = await this.get('/health');
            return { healthy: true, ...response };
        } catch (error) {
            return { healthy: false, error: error.message };
        }
    }
}

// ===========================
// Helper: Safe JSON parser
// ===========================
function tryParseChunk(str) {
    try {
        return JSON.parse(str);
    } catch {
        return str;
    }
}

// ===========================
// Connection Monitor
// ===========================
class ConnectionMonitor {
    constructor() {
        this.isOnline = navigator.onLine;
        this.listeners = [];
        
        window.addEventListener('online', () => {
            this.isOnline = true;
            this.notify('online');
        });
        
        window.addEventListener('offline', () => {
            this.isOnline = false;
            this.notify('offline');
        });
    }

    subscribe(callback) {
        this.listeners.push(callback);
    }

    notify(status) {
        this.listeners.forEach(callback => callback(status));
    }
}

const connectionMonitor = new ConnectionMonitor();

// ===========================
// Exports
// ===========================
export { buildURL, API_CONFIG, connectionMonitor };
export default ApiService;
