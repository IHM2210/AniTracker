let navLinks = document.querySelectorAll('.nav-items a');
let hoverBlock = document.querySelector('.hover-block');
let navList = document.querySelector('.nav-items'); 
let currentPath = window.location.pathname;

    if (currentPath === "/add_anime" || currentPath.startsWith("/edit_anime/") || currentPath.startsWith("/anime/")) {
        currentPath = "/anime";
    }
    else if (currentPath === "/add_media" || currentPath.startsWith("/edit_media/") || currentPath.startsWith("/media/")) {
        currentPath = "/media_list";
    }
    else if (currentPath === "/manage_rankings") {
        currentPath = "/rankings"
    }

function setHoverBlockPosition() {

    let activeLink = Array.from(navLinks).find(link => {
        return link.pathname === currentPath;
    });
    hoverBlock.style.transition = 'none';
    if (activeLink) {
        moveBlock(activeLink);
        hoverBlock.style.visibility = 'visible';
    }
    
    requestAnimationFrame(() => {
        requestAnimationFrame(() => {
            hoverBlock.style.transition = 'all 0.5s ease';
        });
    });
};

function moveBlock(link) {
    let linkPosition = link.getBoundingClientRect();
    let navPosition = navList.getBoundingClientRect();
    
    hoverBlock.style.top = String(linkPosition.top - navPosition.top) + 'px';
    hoverBlock.style.left = '0px';
    hoverBlock.style.width = '210px';
    hoverBlock.style.height = '42px';
}

window.addEventListener('resize', function() {
    // Recalculate hover-box position
    moveBlock(Array.from(navLinks).find(link => {
        return link.pathname === currentPath;
    }));
});

navLinks.forEach(link => {
    link.addEventListener('mouseenter', function() {
        moveBlock(this);
    });
});

navList.addEventListener('mouseleave', function() {
    // Move hoverBlock back to the active link
    let activeLink = Array.from(navLinks).find(link => {
        return link.pathname === currentPath;
    });
    if (activeLink) {
        moveBlock(activeLink);
    }
});



setHoverBlockPosition();

counters = document.querySelectorAll('.count-up');
counters.forEach((counter) => {
    let target = +counter.getAttribute('data-target');
    let count = 0;
    let increment = target / 65;
    console.log(target);
    let updateCounter = () => {
        count += increment;
        if (count < target) {
            counter.innerText = Math.ceil(count);
            requestAnimationFrame(updateCounter);
        } else {
            counter.innerText = target;
        }
    };
    updateCounter();
});

const progressBars = document.querySelectorAll('.progress');

progressBars.forEach(bar => {
    const target = Number(bar.dataset.target);

    if (!Number.isNaN(target)) {
        requestAnimationFrame(() => {
            bar.style.width = `${target}%`;
        });
    }
});