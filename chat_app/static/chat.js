const socket = io();

function sendMessage() {
    const text = document.getElementById("msg").value;
    if (!text) return;
    socket.emit("send_message", { text });
    document.getElementById("msg").value = "";
}

socket.on("receive_message", (data) => {
    const li = document.createElement("li");
    li.innerHTML = `<strong>${data.user}:</strong> ${data.text}`;
    document.getElementById("messages").appendChild(li);
});
