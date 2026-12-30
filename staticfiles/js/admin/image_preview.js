document.addEventListener("DOMContentLoaded", function () {

    const imageInput = document.getElementById("id_image");

    if (!imageInput) {
        return;
    }

    const preview = document.createElement("img");

    preview.style.maxWidth = "300px";
    preview.style.maxHeight = "200px";
    preview.style.display = "none";
    preview.style.marginTop = "10px";

    imageInput.parentElement.appendChild(preview);

    imageInput.addEventListener("change", function () {

        const file = this.files[0];

        if (!file) {
            preview.style.display = "none";
            preview.src = "";
            return;
        }

        const reader = new FileReader();

        reader.onload = function (event) {
            preview.src = event.target.result;
            preview.style.display = "block";
        };

        reader.readAsDataURL(file);
    });

});