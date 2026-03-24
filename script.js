const uploadBox = document.querySelector(".upload-box");
const fileInput = document.querySelector("input[type='file']");
const fileText = document.getElementById("file-name");
const successText = document.getElementById("upload-success");
const uploadIcon = document.querySelector(".upload-icon");
if(uploadBox){
uploadBox.addEventListener("dragover", (e) => {
    e.preventDefault();
    uploadBox.classList.add("drag-active");
});

uploadBox.addEventListener("dragleave", () => {
    uploadBox.classList.remove("drag-active");
});

uploadBox.addEventListener("drop", (e) => {

    e.preventDefault();

    uploadBox.classList.remove("drag-active");

    const files = e.dataTransfer.files;
    fileInput.files = files;

    if(files.length > 0){
        fileText.textContent = "Selected: " + files[0].name;
        document.getElementById("upload-success").textContent =
        "✓ Resume uploaded successfully";
    }

});

/* Show selected file name */

fileInput.addEventListener("change", function() {

    if(fileInput.files.length > 0){

        fileText.textContent = "Selected: " + fileInput.files[0].name;
        successText.textContent = "✓ Resume uploaded successfully";
        uploadIcon.classList.add("active");

        setTimeout(()=>{
            uploadIcon.classList.remove("active");
        },600);

    }

})};

/* ===== Loading Screen Function ===== */

function showLoading(){

document.getElementById("loading-screen").style.display = "flex";

}

document.addEventListener("DOMContentLoaded", function(){

const domainSelect = document.querySelector(".domain-select");
const domainDesc = document.getElementById("domain-desc");

const domainDescriptions = {

"DevOps": "DevOps focuses on CI/CD pipelines, Docker, Kubernetes, and cloud infrastructure automation.",

"Machine Learning": "Machine Learning builds models that learn from data to make predictions and intelligent decisions.",

"Data Science": "Data Science focuses on analyzing data using statistics, visualization and machine learning.",

"Backend": "Backend development focuses on APIs, server-side logic, databases and application architecture.",

"Frontend": "Frontend development focuses on building interactive user interfaces using HTML, CSS and JavaScript."

};

if(domainSelect && domainDesc){

function updateDomainDescription(){

const selectedDomain = domainSelect.value;

if(domainDescriptions[selectedDomain]){
    domainDesc.textContent = domainDescriptions[selectedDomain];
}
else{
    domainDesc.textContent = selectedDomain +
    " focuses on skills and technologies related to this domain.";
}

}

domainSelect.addEventListener("change", updateDomainDescription);

updateDomainDescription();

}

});
