const servicesData = [
  { title: "BMI Checker", desc: "Track your body mass index in one click.", link: "bmi.html" },
  { title: "Heart Rate", desc: "Monitor your heart's performance instantly.", link: "heart.html" },
  { title: "Diet Assistant", desc: "Personalized meal suggestions based on your goals.", link: "diet.html" },
  { title: "Emergency", desc: "Find nearby hospitals & instant first-aid tips.", link: "emergency.html" }
];

// Shuffle array function
function shuffleArray(array) {
  for (let i = array.length - 1; i > 0; i--) {
    let j = Math.floor(Math.random() * (i + 1));
    [array[i], array[j]] = [array[j], array[i]];
  }
}

function displayCards() {
  const container = document.querySelector(".services");
  container.innerHTML = ""; // clear existing cards

  shuffleArray(servicesData); // shuffle cards

  servicesData.forEach(service => {
    const card = document.createElement("div");
    card.classList.add("card");
    card.onclick = () => { window.location.href = service.link; };
    card.innerHTML = `
      ${service.title}
      <span>${service.desc}</span>
    `;
    container.appendChild(card);
  });
}

// Run on page load
displayCards();


