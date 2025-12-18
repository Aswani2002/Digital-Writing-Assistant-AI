document.addEventListener('DOMContentLoaded', () => {
    console.log("script1.js loaded via DOMContentLoaded");

    const signinBtn = document.querySelector('.signin-btn').style.display = 'none';
    const signupBtn = document.querySelector('.signup-btn').style.display = 'none';
    const signupModal = document.getElementById('signupModal');
    const closeBtn = document.querySelector('.close-btn');
    const signupForm = document.querySelector('.signup-form');

    signinBtn.addEventListener('click', () => {
        alert('Sign in functionality coming soon!');
    });

    // Updated signup click handler - removes alert
    signupBtn.addEventListener('click', () => {
        signupModal.style.display = 'hidden';
        document.body.style.overflow = 'hidden';
    });

    const inputText = document.getElementById('inputText');
    const outputText = document.getElementById('outputText');
    const translateBtn = document.getElementById('translateBtn');
    const sourceLanguage = document.getElementById('sourceLanguage');
    const targetLanguage = document.getElementById('targetLanguage');
    const startSpeech = document.getElementById('startSpeech');
    const speakOutput = document.getElementById('speakOutput');
    const swapLanguages = document.getElementById('swapLanguages');

    // Initialize Speech Recognition
    let recognition = null;
    let isListening = false;

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = sourceLanguage.value;
    } else {
        console.warn('Speech Recognition not supported in this browser');
        if (startSpeech) startSpeech.style.display = 'none';
    }

    // Initialize Speech Synthesis
    const synth = window.speechSynthesis;
    let isSpeaking = false;

    // RTL language codes
    const rtlLanguages = ['ar', 'fa', 'he', 'ur'];

    // Function to update text direction
    function updateTextDirection(language, element) {
        const container = element.closest('.input-controls, .output-controls') ||
            element.closest('.text-input') ||
            element.closest('.text-output');
        if (container) {
            if (rtlLanguages.includes(language)) {
                container.classList.add('rtl-text');
                container.classList.remove('ltr-text');
            } else {
                container.classList.add('ltr-text');
                container.classList.remove('rtl-text');
            }
        }
    }

    // Enhanced speak function with better language support
    function speakText(text, lang) {
        // Stop any ongoing speech
        if (synth.speaking) {
            synth.cancel();
            isSpeaking = false;
            if (speakOutput) speakOutput.classList.remove('speaking');
            return;
        }

        if (!text || text.trim() === '') {
            console.warn('No text to speak');
            return;
        }

        try {
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.lang = lang || 'en-US';
            utterance.rate = 1.0;
            utterance.pitch = 1.0;
            utterance.volume = 1.0;

            // Get available voices
            const voices = synth.getVoices();

            // Try to find a matching voice for the language
            let voice = voices.find(v => v.lang.startsWith(lang));
            if (!voice && lang.includes('-')) {
                voice = voices.find(v => v.lang.startsWith(lang.split('-')[0]));
            }
            if (!voice) {
                voice = voices[0];
            }

            if (voice) {
                utterance.voice = voice;
            }

            utterance.onstart = () => {
                isSpeaking = true;
                if (speakOutput) speakOutput.classList.add('speaking');
                console.log('Speech started');
            };

            utterance.onend = () => {
                isSpeaking = false;
                if (speakOutput) speakOutput.classList.remove('speaking');
                console.log('Speech ended');
            };

            utterance.onerror = (event) => {
                isSpeaking = false;
                if (speakOutput) speakOutput.classList.remove('speaking');
                console.error('Speech synthesis error:', event.error);
            };

            synth.speak(utterance);
        } catch (error) {
            console.error('Error in speakText:', error);
            isSpeaking = false;
            if (speakOutput) speakOutput.classList.remove('speaking');
        }
    }

    // Speech Recognition Setup
    if (recognition) {
        recognition.onstart = () => {
            isListening = true;
            if (startSpeech) startSpeech.classList.add('listening');
            console.log('Listening started...');
        };

        recognition.onresult = (event) => {
            let transcript = '';
            for (let i = event.resultIndex; i < event.results.length; i++) {
                transcript += event.results[i][0].transcript;
            }

            if (event.results[0].isFinal) {
                inputText.value = transcript;
                console.log('Recognized text:', transcript);
                // Auto-translate after capturing speech
                setTimeout(() => {
                    translateBtn.click();
                }, 500);
            }
        };

        recognition.onend = () => {
            isListening = false;
            if (startSpeech) startSpeech.classList.remove('listening');
            console.log('Listening stopped');
        };

        recognition.onerror = (event) => {
            isListening = false;
            if (startSpeech) startSpeech.classList.remove('listening');
            console.error('Speech recognition error:', event.error);
            if (event.error === 'no-speech') {
                alert('No speech was detected. Please try again.');
            } else if (event.error === 'network') {
                alert('Network error occurred. Please check your connection.');
            } else {
                alert('Error: ' + event.error);
            }
        };

        // Start/Stop speech recognition button
        if (startSpeech) {
            startSpeech.addEventListener('click', (e) => {
                e.preventDefault();
                if (isListening) {
                    recognition.stop();
                } else {
                    console.log("Starting speech recognition...");
                    inputText.value = '';
                    recognition.lang = sourceLanguage.value;
                    try {
                        recognition.start();
                    } catch (error) {
                        console.error('Error starting recognition:', error);
                        alert("Error starting speech: " + error.message);
                    }
                }
            });
        }
    } else {
        if (startSpeech) startSpeech.style.display = 'none';
    }

    // Speak output button handler
    if (speakOutput) {
        speakOutput.addEventListener('click', (e) => {
            e.preventDefault();
            const textToSpeak = outputText.value || inputText.value;
            if (textToSpeak.trim()) {
                speakText(textToSpeak, targetLanguage.value);
            } else {
                alert('No text to speak. Please translate something first.');
            }
        });
    }

    // Swap languages button
    if (swapLanguages) {
        swapLanguages.addEventListener('click', (e) => {
            e.preventDefault();
            const tempLang = sourceLanguage.value;
            sourceLanguage.value = targetLanguage.value;
            targetLanguage.value = tempLang;

            const tempText = inputText.value;
            inputText.value = outputText.value;
            outputText.value = tempText;

            updateTextDirection(sourceLanguage.value, inputText);
            updateTextDirection(targetLanguage.value, outputText);
        });
    }

    // Translate logic handled by inline script in Translate.html


    // Update event listeners
    sourceLanguage.addEventListener('change', () => {
        updateTextDirection(sourceLanguage.value, inputText);
        if (recognition) {
            recognition.lang = sourceLanguage.value;
        }
    });

    targetLanguage.addEventListener('change', () => {
        updateTextDirection(targetLanguage.value, outputText);
    });

    // Initialize text direction
    updateTextDirection(sourceLanguage.value, inputText);
    updateTextDirection(targetLanguage.value, outputText);

    // Load voices when available
    window.speechSynthesis.onvoiceschanged = () => {
        const voices = synth.getVoices();
        console.log('Available voices:', voices.length);
    };

    // Close modal when clicking close button
    closeBtn.addEventListener('click', () => {
        signupModal.style.display = 'none';
        document.body.style.overflow = ''; // Restore scrolling
    });

    // Close modal when clicking outside
    signupModal.addEventListener('click', (e) => {
        if (e.target === signupModal) {
            signupModal.style.display = 'none';
            document.body.style.overflow = '';
        }
    });

    // Handle form submission
    signupForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const formData = {
            fullname: document.getElementById('fullname').value,
            email: document.getElementById('email').value,
            password: document.getElementById('password').value,
            confirmPassword: document.getElementById('confirmPassword').value
        };

        // Basic validation
        if (formData.password !== formData.confirmPassword) {
            alert('Passwords do not match!');
            return;
        }

        // Here you would typically send the data to a server
        console.log('Form submitted:', formData);
        alert('Account created successfully!');
        signupModal.style.display = 'none';
        document.body.style.overflow = '';
        signupForm.reset();
    });
});


