document.addEventListener('DOMContentLoaded', () => {
    const lockScreen = document.querySelector('.container');
    let startY = 0;
    let endY = 0;
    let threshold = 50;
    let lastScrollTime = 0;

    // 📱 터치 이벤트 (모바일 기기용)
    lockScreen.addEventListener('touchstart', (e) => {
        startY = e.touches[0].clientY;
    });

    lockScreen.addEventListener('touchend', (e) => {
        endY = e.changedTouches[0].clientY;
        handleSwipe();
    });

    // 🖱️ 마우스 드래그 (데스크탑용)
    lockScreen.addEventListener('mousedown', (e) => {
        startY = e.clientY;
    });

    lockScreen.addEventListener('mouseup', (e) => {
        endY = e.clientY;
        handleSwipe();
    });

    // 💻 휠 이벤트 (터치패드 포함한 스크롤 기반)
    lockScreen.addEventListener('wheel', (e) => {
        const now = Date.now();
        if (now - lastScrollTime < 1000) return; // debounce
        if (e.deltaY > 30) { // 위로 스와이프 시
            console.log('휠 기반 위로 스크롤 감지!');
            lastScrollTime = now;
            window.location.href = '/main';
        }
    });

    // 공통 처리 함수
    function handleSwipe() {
        if (startY - endY > threshold) {
            console.log('터치/마우스 기반 위로 스와이프 감지!');
            window.location.href = '/main';
        } else if (endY - startY > threshold) {
            console.log('터치/마우스 기반 아래로 스와이프 감지!');
        } else {
            console.log('짧은 스와이프, 무시');
        }
        startY = 0;
        endY = 0;
    }
});
