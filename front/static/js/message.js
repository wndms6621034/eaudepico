document.addEventListener('DOMContentLoaded', function () {
    const chatInput = document.querySelector('#chatMessageInput');
    const sendButton = document.querySelector('#sendButton');
    const messagesDisplay = document.querySelector('.messages-display');

    let inputStage = 'song';
    let songTitle = '';
    let artistName = '';
    let typingIndicator = null;
    let inputLocked = false;

    function addMessageToChat(text, type) {
        const newMessageDiv = document.createElement('div');
        newMessageDiv.classList.add('message', type);

        const messageBubble = document.createElement('div');
        messageBubble.classList.add('message-bubble');
        messageBubble.classList.add(type === 'sent' ? 'blue' : 'gray');

        const messageP = document.createElement('p');
        messageP.textContent = text;

        messageBubble.appendChild(messageP);
        newMessageDiv.appendChild(messageBubble);
        messagesDisplay.appendChild(newMessageDiv);
        messagesDisplay.scrollTop = messagesDisplay.scrollHeight;
    }

    function showTypingIndicator() {
        removeTypingIndicator();
        typingIndicator = document.createElement('div');
        typingIndicator.classList.add('message', 'received');
        typingIndicator.innerHTML = '<div class="message-bubble gray"><p>입력 중...</p></div>';
        messagesDisplay.appendChild(typingIndicator);
        messagesDisplay.scrollTop = messagesDisplay.scrollHeight;
    }

    function removeTypingIndicator() {
        if (typingIndicator) {
            messagesDisplay.removeChild(typingIndicator);
            typingIndicator = null;
        }
    }

    function retryInput() {
        inputStage = 'song';
        chatInput.placeholder = '노래 제목을 다시 입력하세요';
        inputLocked = false;
    }

    function getProperSubjectMarker(name) {
        const lastChar = name.charAt(name.length - 1);
        const code = lastChar.charCodeAt(0);
        const hasFinalConsonant = (code - 0xac00) % 28 !== 0;
        return hasFinalConsonant ? '이' : '가';
    }

    function handleInput() {
        if (inputLocked) return;
        const userInput = chatInput.value.trim();
        if (userInput === '') return;

        inputLocked = true;

        if (inputStage === 'song') {
            songTitle = userInput;
            addMessageToChat(`아 혹시 저번에 너네 집에서 ${songTitle} 들었을 때 났던 향 기억나?`, 'sent');
            chatInput.value = '';
            chatInput.placeholder = '가수를 입력하세요';
            inputStage = 'artist';
            inputLocked = false;
        }

        else if (inputStage === 'artist') {
            artistName = userInput;
            const marker = getProperSubjectMarker(artistName);
            addMessageToChat(`그거 ${artistName}${marker} 부른 거 있잖아...!!`, 'sent');
            chatInput.value = '';
            chatInput.placeholder = '메시지를 입력하세요';

            setTimeout(() => {
                addMessageToChat("그거 무슨 향인지 궁금해서..ㅠ", 'sent');

                setTimeout(() => {
                    addMessageToChat("참고로 이걸 구실로 어떻게 다시 해보자는 거 아니니까 진짜 향만 알려주라", 'sent');

                    setTimeout(() => {
                        showTypingIndicator();

                        fetch('/generate', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({
                                song_title: songTitle,
                                artist_name: artistName
                            })
                        })
                        .then(response => response.json())
                        .then(data => {
                            removeTypingIndicator();

                            if (data.error) {
                                addMessageToChat("ㅋㅋㅋ 그냥 연락하고싶어서 연락했구나... 그런 노래는 들은 적 없는데?", 'received');
                                setTimeout(() => {
                                    addMessageToChat("다시 제대로 입력해줘ㅠ", 'received');
                                    retryInput();
                                }, 1500);
                                return;
                            }

                            const notes = data.notes || {};
                            const percents = data.amounts_ml || {};

                            setTimeout(() => {
                                addMessageToChat("ㅋㅋㅋㅋㅋㅋㅋㅋㅋㅋ", 'received');
                                setTimeout(() => {
                                    addMessageToChat("아", 'received');
                                    setTimeout(() => {
                                        addMessageToChat(`탑은 ${notes.top}, 미들은 ${notes.middle}, 베이스는 ${notes.base}`, 'received');
                                        setTimeout(() => {
                                            addMessageToChat("ㄱㅅㄱㅅ", 'sent');
                                            setTimeout(() => {
                                                addMessageToChat("어이없겠지만 혹시 향료 비율도 알려줄 수 있어?", 'sent');
                                                setTimeout(() => {
                                                    addMessageToChat("어이없는데 웃겨서 말해줄게", 'received');
                                                    setTimeout(() => {
                                                        addMessageToChat(`${notes.top}: ${percents.top}% / ${notes.middle}: ${percents.middle}% / ${notes.base}: ${percents.base}%`, 'received');
                                                        setTimeout(() => {
                                                            addMessageToChat("ㄱㅅㄱㅅ", 'sent');
                                                            setTimeout(() => {
                                                                addMessageToChat("야 너 진짜 이게 목적이네..", 'received');
                                                                inputLocked = false;
                                                            }, 1500);
                                                        }, 1500);
                                                    }, 1500);
                                                }, 1500);
                                            }, 1500);
                                        }, 1500);
                                    }, 1500);
                                }, 1500);
                            }, 1500);
                        })
                        .catch(err => {
                            removeTypingIndicator();
                            console.error(err);
                            addMessageToChat("에러났어. 다시 시도해줘ㅠ", 'received');
                            inputLocked = false;
                        });
                    }, 1500);
                }, 1300);
            }, 1000);
        }
    }

    sendButton.addEventListener('click', handleInput);
    chatInput.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') {
            e.preventDefault();
            setTimeout(() => {
                handleInput();
            }, 0);
        }
    });

    // ⌨️ Esc 키로 페이지 초기화
    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') {
            location.reload();
        }
    });
});
