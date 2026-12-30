document.addEventListener("DOMContentLoaded", () => {

  const track = document.querySelector(".hero-track");
  const slides = document.querySelectorAll(".hero-track > article");

  if (!track || slides.length === 0) return;

  let index = 0;
  let startX = 0;
  let isDragging = false;
  let autoSlide;

  function goToSlide(i) {
    index = (i + slides.length) % slides.length;
    track.style.transform = `translateX(-${index * 100}%)`;
  }

  function startAutoSlide() {
    autoSlide = setInterval(() => {
      goToSlide(index + 1);
    }, 5000);
  }

  function stopAutoSlide() {
    clearInterval(autoSlide);
  }

  startAutoSlide();

  // touch
  track.addEventListener("touchstart", (e) => {
    startX = e.touches[0].clientX;
    isDragging = true;
    stopAutoSlide();
  });

  track.addEventListener("touchend", (e) => {
    if (!isDragging) return;

    let endX = e.changedTouches[0].clientX;
    let diff = startX - endX;

    if (diff > 50) goToSlide(index + 1);
    else if (diff < -50) goToSlide(index - 1);

    isDragging = false;
    startAutoSlide();
  });

  // mouse
  let isDown = false;

  track.addEventListener("mousedown", (e) => {
    isDown = true;
    startX = e.clientX;
    stopAutoSlide();
  });

  track.addEventListener("mouseup", (e) => {
    if (!isDown) return;

    let diff = startX - e.clientX;

    if (diff > 50) goToSlide(index + 1);
    else if (diff < -50) goToSlide(index - 1);

    isDown = false;
    startAutoSlide();
  });

});
