// Ana sayfanın hareketleri. Hareket kapalıysa ya da betik çalışmazsa her şey olduğu gibi görünür.
(() => {
  if (!document.documentElement.classList.contains("hareketli")) return;

  // Talep cümlesi harf harf yazılır. Yeri baştan ayrıldığı için kutu büyüyüp sayfayı oynatmaz.
  const yazi = document.getElementById("yazi");
  const tam = yazi.textContent;
  yazi.parentElement.style.minHeight = `${yazi.parentElement.offsetHeight}px`;
  let n = 0;
  yazi.textContent = "";
  setTimeout(function yaz() {
    yazi.textContent = tam.slice(0, ++n);
    if (n < tam.length) setTimeout(yaz, 34);
  }, 700);

  // Fiş satırları ve bölümler ekrana girdikçe belirir.
  let sira = 0, sifirla;
  const gozcu = new IntersectionObserver((girdiler) => {
    for (const g of girdiler) {
      // Hızlı kaydırmada atlanan (yukarıda kalan) öğe de görünür olur.
      if (!g.isIntersecting && g.boundingClientRect.top > 0) continue;
      g.target.style.transitionDelay = `${sira++ * 130}ms`;
      g.target.classList.add("gorunur");
      gozcu.unobserve(g.target);
    }
    clearTimeout(sifirla);
    sifirla = setTimeout(() => { sira = 0; }, 80);
  }, { rootMargin: "0px 0px -18% 0px" });
  document.querySelectorAll(".satir, .belir").forEach((o) => gozcu.observe(o));
  // Sayfanın en altındakiler kenar payı yüzünden gizli kalmasın.
  addEventListener("scroll", () => {
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4)
      document.querySelectorAll(".satir, .belir").forEach((o) => o.classList.add("gorunur"));
  }, { passive: true });

  // Rakamlar sayarak gelir.
  const say = new IntersectionObserver((girdiler) => {
    for (const g of girdiler) {
      if (!g.isIntersecting) continue;
      say.unobserve(g.target);
      const hedef = Number(g.target.dataset.say);
      g.target.style.setProperty("--en", `${g.target.offsetWidth}px`);
      let ilk;
      requestAnimationFrame(function adim(t) {
        ilk ??= t;
        const p = Math.min((t - ilk) / 1100, 1);
        g.target.textContent = Math.round(hedef * (1 - (1 - p) ** 3)).toLocaleString("tr-TR");
        if (p < 1) requestAnimationFrame(adim);
      });
    }
  }, { threshold: 0.6 });
  document.querySelectorAll("[data-say]").forEach((o) => say.observe(o));
})();
