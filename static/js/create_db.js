let fieldCount = 1;

document.getElementById("add-field").addEventListener("click", () => {
    fieldCount++;

    const container = document.getElementById("fields-container");

    const fieldRow = document.createElement("div");
    fieldRow.classList.add("field-row");

    fieldRow.innerHTML = `
        <label>Nombre del Campo ${fieldCount}:</label>
        <input type="text" name="field-name-${fieldCount}" required>

        <label>Tipo de Dato:</label>
        <select name="field-type-${fieldCount}" required>
            <option value="VARCHAR(255)">Texto</option>
            <option value="INT">Número Entero</option>
            <option value="FLOAT">Decimal</option>
            <option value="DATE">Fecha</option>
        </select>
    `;

    container.appendChild(fieldRow);
});