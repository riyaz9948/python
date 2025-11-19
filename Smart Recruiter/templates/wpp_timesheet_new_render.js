// Render timesheets grouped by submission date/time
function renderTimesheets(filteredData = null) {
    const container = document.getElementById('timesheetGroupsContainer');
    container.innerHTML = '';
    
    const dataToRender = filteredData || timesheetData;
    
    // Group timesheets by submittedAt
    const groupedData = {};
    dataToRender.forEach(timesheet => {
        const submitTime = timesheet.submittedAt || 'Unknown';
        if (!groupedData[submitTime]) {
            groupedData[submitTime] = [];
        }
        groupedData[submitTime].push(timesheet);
    });
    
    // Sort submission times in descending order (latest first)
    const sortedSubmitTimes = Object.keys(groupedData).sort().reverse();
    
    // Render each group
    sortedSubmitTimes.forEach(submitTime => {
        const group = groupedData[submitTime];
        const groupDiv = document.createElement('div');
        groupDiv.className = 'timesheet-group';
        
        // Group header
        const header = document.createElement('div');
        header.className = 'timesheet-group-header';
        header.textContent = `📅 Timesheet Request (${submitTime})`;
        groupDiv.appendChild(header);
        
        // Table container
        const tableContainer = document.createElement('div');
        tableContainer.className = 'table-container';
        
        const table = document.createElement('table');
        table.innerHTML = `
            <thead>
                <tr>
                    <th class="checkbox-cell">
                        <input type="checkbox" class="group-select-all" onchange="toggleGroupSelectAll(this, '${submitTime}')" checked>
                    </th>
                    <th>Name</th>
                    <th>Approver</th>
                    <th>Billable Days</th>
                    <th>Current Location</th>
                    <th>Rate (USD)/Day</th>
                    <th>Invoice Amount (USD)</th>
                    <th>Remark</th>
                    <th>Action</th>
                    <th>Invoice</th>
                </tr>
            </thead>
            <tbody class="group-tbody" data-submit-time="${submitTime}">
            </tbody>
        `;
        
        const tbody = table.querySelector('tbody');
        group.forEach((timesheet, index) => {
            const row = document.createElement('tr');
            row.dataset.timesheetId = timesheet.id || index;
            row.dataset.submittedAt = timesheet.submittedAt || '';
            
            // Check if this timesheet has been processed
            const isProcessed = processedTimesheets.has(timesheet.id);
            
            row.innerHTML = `
                <td class="checkbox-cell">
                    <input type="checkbox" class="row-checkbox" ${!isProcessed ? 'checked' : ''} ${isProcessed ? 'disabled' : ''}>
                </td>
                <td>${timesheet.name}</td>
                <td>${timesheet.approver}</td>
                <td>${timesheet.billableDays}</td>
                <td>${timesheet.location}</td>
                <td>$${timesheet.rate}</td>
                <td class="invoice-amount">$${timesheet.invoiceAmount.toLocaleString('en-US', {minimumFractionDigits: 2})}</td>
                <td id="remark-${timesheet.id}">-</td>
                <td id="action-${timesheet.id}">
                    ${!isProcessed ? `
                        <button class="btn btn-primary" onclick="approveTimesheet(${timesheet.id})" style="padding: 0.4rem 0.8rem; font-size: 0.85rem; margin-right: 0.5rem;">✅ Approve</button>
                        <button class="btn btn-danger" onclick="rejectTimesheet(${timesheet.id})" style="padding: 0.4rem 0.8rem; font-size: 0.85rem;">❌ Reject</button>
                    ` : '<span style="color: #999;">Processed</span>'}
                </td>
                <td id="invoice-${timesheet.id}">-</td>
            `;
            tbody.appendChild(row);
        });
        
        tableContainer.appendChild(table);
        groupDiv.appendChild(tableContainer);
        
        // Submit section for each group
        const submitSection = document.createElement('div');
        submitSection.className = 'submit-section';
        submitSection.innerHTML = `
            <div class="submit-info">
                <strong>Total in this batch:</strong> <span class="group-total">${group.length}</span> | 
                <strong>Selected:</strong> <span class="group-selected">${group.filter(t => !processedTimesheets.has(t.id)).length}</span>
            </div>
            <div style="display: flex; gap: 1rem;">
                <button class="btn btn-primary" onclick="approveGroupSelected('${submitTime}')" style="background: #28a745;">✅ Approve Selected</button>
            </div>
        `;
        groupDiv.appendChild(submitSection);
        
        container.appendChild(groupDiv);
    });
    
    updateCounts();
}

// Toggle select all for a specific group
function toggleGroupSelectAll(checkbox, submitTime) {
    const tbody = document.querySelector(`tbody[data-submit-time="${submitTime}"]`);
    const checkboxes = tbody.querySelectorAll('.row-checkbox:not([disabled])');
    checkboxes.forEach(cb => cb.checked = checkbox.checked);
    updateGroupCounts(submitTime);
    updateCounts();
}

// Update counts for a specific group
function updateGroupCounts(submitTime) {
    const tbody = document.querySelector(`tbody[data-submit-time="${submitTime}"]`);
    const groupSection = tbody.closest('.timesheet-group');
    const totalRows = tbody.querySelectorAll('tr').length;
    const selectedRows = tbody.querySelectorAll('.row-checkbox:checked').length;
    
    groupSection.querySelector('.group-total').textContent = totalRows;
    groupSection.querySelector('.group-selected').textContent = selectedRows;
}

// Approve selected timesheets in a specific group
function approveGroupSelected(submitTime) {
    const tbody = document.querySelector(`tbody[data-submit-time="${submitTime}"]`);
    const selectedCheckboxes = tbody.querySelectorAll('.row-checkbox:checked');
    
    if (selectedCheckboxes.length === 0) {
        showPopup('No Selection', 'Please select at least one timesheet to approve!', '⚠️');
        return;
    }
    
    const count = selectedCheckboxes.length;
    
    // Show message with candidate count
    showPopup('Approve Selected Timesheets', `You are about to approve ${count} candidate${count > 1 ? 's' : ''} timesheet${count > 1 ? 's' : ''}. Do you want to proceed?`, '✅');
    
    // Show approve modal for multiple
    isMultipleApprove = true;
    currentSubmitTime = submitTime;
    document.getElementById('approveMessage').textContent = `Do you want to approve ${count} selected timesheet${count > 1 ? 's' : ''}?`;
    document.getElementById('approveTermsCheckbox').checked = false;
    document.getElementById('approveModal').style.display = 'flex';
}
