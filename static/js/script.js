// Format Rupiah
function formatRupiah(angka) {
    var rupiah = '';
    var angkarev = angka.toString().split('').reverse().join('');
    for(var i = 0; i < angkarev.length; i++) {
        if(i%3 === 0) {
            rupiah += angkarev.substr(i,3) + '.';
        }
    }
    return 'Rp ' + rupiah.split('',rupiah.length-1).reverse().join('');
}

// Real-time clock
function updateClock() {
    var now = new Date();
    var dateTime = now.toLocaleString('id-ID');
    var clockElement = document.getElementById('realtime-clock');
    if(clockElement) {
        clockElement.innerHTML = dateTime;
    }
}

setInterval(updateClock, 1000);
updateClock();

// Confirm delete
function confirmDelete(itemName) {
    return confirm('Yakin hapus ' + itemName + '?');
}

// Export to CSV
function exportToCSV(tableId, filename) {
    var table = document.getElementById(tableId);
    var rows = table.querySelectorAll('tr');
    var csv = [];
    
    for(var i = 0; i < rows.length; i++) {
        var row = [];
        var cols = rows[i].querySelectorAll('td, th');
        for(var j = 0; j < cols.length; j++) {
            row.push('"' + cols[j].innerText + '"');
        }
        csv.push(row.join(','));
    }
    
    var blob = new Blob([csv.join('\n')], {type: 'text/csv'});
    var link = document.createElement('a');
    link.download = filename + '.csv';
    link.href = URL.createObjectURL(blob);
    link.click();
}

// Search table
function searchTable(inputId, tableId) {
    var input = document.getElementById(inputId);
    var filter = input.value.toUpperCase();
    var table = document.getElementById(tableId);
    var tr = table.getElementsByTagName('tr');
    
    for(var i = 1; i < tr.length; i++) {
        var td = tr[i].getElementsByTagName('td')[1];
        if(td) {
            if(td.innerHTML.toUpperCase().indexOf(filter) > -1) {
                tr[i].style.display = '';
            } else {
                tr[i].style.display = 'none';
            }
        }
    }
}

// DOM Ready
document.addEventListener('DOMContentLoaded', function() {
    console.log('Sistem Siap Digunakan');
});