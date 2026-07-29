// 手機版漢堡選單切換開關
const hamburgerBtn = document.getElementById('hamburger-btn');
const navbarMenu = document.getElementById('navbar-menu');

hamburgerBtn.addEventListener('click', () => {
    hamburgerBtn.classList.toggle('active');
    navbarMenu.classList.toggle('open');
});

// 點擊連結後自動關閉手機選單
document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', () => {
        hamburgerBtn.classList.remove('active');
        navbarMenu.classList.remove('open');
    });
});
