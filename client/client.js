// LiveKit client for the demo
class LiveKitDemo {
    constructor() {
        this.room = null;
        this.connected = false;
        this.latencyTests = [];
        this.beepStartTime = null;
        
        // Configuration
        this.config = {
            url: 'ws://localhost:7880',
            token: null, // Will be generated
            roomName: 'demo-room'
        };
        
        this.initializeUI();
    }
    
    initializeUI() {
        this.connectBtn = document.getElementById('connectBtn');
        this.disconnectBtn = document.getElementById('disconnectBtn');
        this.testLatencyBtn = document.getElementById('testLatencyBtn');
        this.status = document.getElementById('status');
        this.participantList = document.getElementById('participantList');
        this.latencyResults = document.getElementById('latencyResults');
        
        this.connectBtn.addEventListener('click', () => this.connect());
        this.disconnectBtn.addEventListener('click', () => this.disconnect());
        this.testLatencyBtn.addEventListener('click', () => this.testLatency());
    }
    
    async generateToken() {
        // In a real app, this would be done server-side
        // For demo purposes, we'll use a simple token generation
        const token = await this.createAccessToken(
            'devkey',
            'secret',
            this.config.roomName,
            `user_${Math.random().toString(36).substr(2, 9)}`
        );
        return token;
    }
    
    async createAccessToken(apiKey, secret, roomName, identity) {
        // Simple JWT-like token for demo (in production, use proper JWT library)
        const payload = {
            video: true,
            audio: true,
            room: roomName,
            identity: identity,
            exp: Math.floor(Date.now() / 1000) + (24 * 60 * 60) // 24 hours
        };
        
        // For demo purposes, we'll use a base64 encoded payload
        // In production, use proper JWT signing with the secret
        return btoa(JSON.stringify(payload));
    }
    
    async connect() {
        try {
            this.updateStatus('Connecting...', false);
            
            // Create room instance
            this.room = new LivekitClient.Room({
                adaptiveStream: true,
                dynacast: true,
            });
            
            // Set up event listeners
            this.setupEventListeners();
            
            // Generate token (in production, this should be done server-side)
            const token = await this.generateToken();
            
            // Connect to room
            await this.room.connect(this.config.url, token);
            
            // Enable camera and microphone
            await this.room.localParticipant.enableCameraAndMicrophone();
            
            this.connected = true;
            this.updateStatus('Connected to room: ' + this.config.roomName, true);
            
            this.connectBtn.disabled = true;
            this.disconnectBtn.disabled = false;
            this.testLatencyBtn.disabled = false;
            
        } catch (error) {
            console.error('Failed to connect:', error);
            this.updateStatus('Failed to connect: ' + error.message, false);
        }
    }
    
    async disconnect() {
        if (this.room) {
            await this.room.disconnect();
            this.room = null;
        }
        
        this.connected = false;
        this.updateStatus('Disconnected', false);
        
        this.connectBtn.disabled = false;
        this.disconnectBtn.disabled = true;
        this.testLatencyBtn.disabled = true;
        
        this.updateParticipantList([]);
    }
    
    setupEventListeners() {
        this.room.on(LivekitClient.RoomEvent.Connected, () => {
            console.log('Connected to room');
        });
        
        this.room.on(LivekitClient.RoomEvent.Disconnected, () => {
            console.log('Disconnected from room');
            this.connected = false;
            this.updateStatus('Disconnected', false);
        });
        
        this.room.on(LivekitClient.RoomEvent.ParticipantConnected, (participant) => {
            console.log('Participant connected:', participant.identity);
            this.updateParticipantList();
        });
        
        this.room.on(LivekitClient.RoomEvent.ParticipantDisconnected, (participant) => {
            console.log('Participant disconnected:', participant.identity);
            this.updateParticipantList();
        });
        
        this.room.on(LivekitClient.RoomEvent.TrackSubscribed, (track, publication, participant) => {
            console.log('Track subscribed:', track.kind, 'from', participant.identity);
            
            if (track.kind === LivekitClient.Track.Kind.Audio) {
                // Listen for audio from the agent for latency measurement
                if (participant.identity.includes('pipecat') || participant.identity.includes('agent')) {
                    this.handleAgentAudio(track);
                }
                
                // Attach audio element for playback
                const audioElement = track.attach();
                document.body.appendChild(audioElement);
            }
        });
        
        this.room.on(LivekitClient.RoomEvent.TrackUnsubscribed, (track, publication, participant) => {
            console.log('Track unsubscribed:', track.kind, 'from', participant.identity);
            track.detach();
        });
    }
    
    handleAgentAudio(track) {
        // Simple approach: detect any audio response from agent after beep
        const audioElement = track.attach();
        audioElement.addEventListener('play', () => {
            if (this.beepStartTime) {
                const latency = Date.now() - this.beepStartTime;
                this.recordLatency(latency);
                this.beepStartTime = null;
            }
        });
    }
    
    updateStatus(message, isConnected) {
        this.status.textContent = 'Status: ' + message;
        this.status.className = isConnected ? 'status connected' : 'status disconnected';
    }
    
    updateParticipantList() {
        if (!this.room) {
            this.participantList.innerHTML = '<p>No participants</p>';
            return;
        }
        
        const participants = Array.from(this.room.participants.values());
        participants.push(this.room.localParticipant);
        
        if (participants.length === 0) {
            this.participantList.innerHTML = '<p>No participants</p>';
            return;
        }
        
        const html = participants.map(p => `
            <div class=\"participant\">
                <strong>${p.identity}</strong> 
                ${p === this.room.localParticipant ? '(You)' : ''}
                <br>
                <small>
                    Audio: ${p.audioTrackPublications.size > 0 ? 'On' : 'Off'} | 
                    Video: ${p.videoTrackPublications.size > 0 ? 'On' : 'Off'}
                </small>
            </div>
        `).join('');
        
        this.participantList.innerHTML = html;
    }
    
    async testLatency() {
        if (!this.connected || !this.room) {
            alert('Please connect to the room first');
            return;
        }
        
        try {
            // Record start time
            this.beepStartTime = Date.now();
            
            // Generate a beep sound and speak it
            // We'll use Web Audio API to generate a beep
            const audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const oscillator = audioContext.createOscillator();
            const gainNode = audioContext.createGain();
            
            oscillator.connect(gainNode);
            gainNode.connect(audioContext.destination);
            
            oscillator.frequency.setValueAtTime(800, audioContext.currentTime); // 800 Hz beep
            gainNode.gain.setValueAtTime(0, audioContext.currentTime);
            gainNode.gain.linearRampToValueAtTime(0.1, audioContext.currentTime + 0.01);
            gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.5);
            
            oscillator.start(audioContext.currentTime);
            oscillator.stop(audioContext.currentTime + 0.5);
            
            // Also announce the test to the agent
            this.announceLatencyTest();
            
        } catch (error) {
            console.error('Error testing latency:', error);
            alert('Error testing latency: ' + error.message);
        }
    }
    
    async announceLatencyTest() {
        // Use SpeechSynthesis to announce the test
        // This will be picked up by the agent
        const utterance = new SpeechSynthesisUtterance('Latency test beep');
        utterance.volume = 0.7;
        utterance.rate = 1.0;
        utterance.pitch = 1.0;
        
        speechSynthesis.speak(utterance);
    }
    
    recordLatency(latency) {
        this.latencyTests.push({
            timestamp: new Date().toISOString(),
            latency: latency
        });
        
        this.updateLatencyResults();
        
        // Log to console for debugging
        console.log(`Latency measured: ${latency}ms`);
    }
    
    updateLatencyResults() {
        if (this.latencyTests.length === 0) {
            this.latencyResults.innerHTML = '<p>No measurements yet</p>';
            return;
        }
        
        const recent = this.latencyTests.slice(-5); // Show last 5 measurements
        const average = this.latencyTests.reduce((sum, test) => sum + test.latency, 0) / this.latencyTests.length;
        
        const html = `
            <p><strong>Average Latency:</strong> ${Math.round(average)}ms</p>
            <p><strong>Recent Measurements:</strong></p>
            <ul>
                ${recent.map(test => `
                    <li>${Math.round(test.latency)}ms (${new Date(test.timestamp).toLocaleTimeString()})</li>
                `).join('')}
            </ul>
            <p><em>Target: &lt;600ms ${average < 600 ? '✅' : '❌'}</em></p>
        `;
        
        this.latencyResults.innerHTML = html;
    }
}

// Initialize the demo when page loads
document.addEventListener('DOMContentLoaded', () => {
    window.demo = new LiveKitDemo();
    console.log('LiveKit Demo initialized');
});