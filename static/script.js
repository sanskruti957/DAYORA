
let waterIntake = 0;

const dailyGoal = 2000;

function updateWaterDisplay() {

    document.getElementById("waterAmount").innerText =
        waterIntake + " ml";

    document.getElementById("waterGoal").innerText =
        "Daily goal: " + dailyGoal + " ml";

    let percentage = Math.min(
        (waterIntake / dailyGoal) * 100,
        100
    );

    document.getElementById("waterProgress").style.width =
        percentage + "%";

    if (waterIntake >= dailyGoal) {
        document.getElementById("waterMessage").innerText =
            "Daily goal reached! Great job! 🌿";
    }

    else if (waterIntake > 0) {
        document.getElementById("waterMessage").innerText =
            "Nice progress! Keep going. 💚";
    }

    else {
        document.getElementById("waterMessage").innerText =
            "Let's get started!";
    }
}

function addWater(amount) {

    waterIntake += amount;

    updateWaterDisplay();
}

function resetWater() {

    waterIntake = 0;

    updateWaterDisplay();
}
