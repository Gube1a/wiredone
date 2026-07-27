document.addEventListener('DOMContentLoaded', function () {

  // დაადასტურე სტატიის წაშლა
  document.querySelectorAll('form.confirm-delete').forEach(function (form) {
    form.addEventListener('submit', function (event) {
      var message = form.getAttribute('data-confirm') || 'ნამდვილად გსურთ წაშლა?';
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  });

  // ატვირთული სურათის live-გადახედვა
  var imageInput = document.getElementById('image-input');
  var previewWrap = document.getElementById('image-preview-wrap');
  var previewImg = document.getElementById('image-preview');

  if (imageInput && previewWrap && previewImg) {
    imageInput.addEventListener('change', function () {
      var file = imageInput.files && imageInput.files[0];
      if (!file) {
        previewWrap.style.display = 'none';
        return;
      }
      var reader = new FileReader();
      reader.onload = function (e) {
        previewImg.src = e.target.result;
        previewWrap.style.display = 'block';
      };
      reader.readAsDataURL(file);
    });
  }

  // flash შეტყობინებების ავტომატური გაქრობა
  document.querySelectorAll('.flash').forEach(function (flash) {
    setTimeout(function () {
      flash.style.transition = 'opacity 0.4s ease';
      flash.style.opacity = '0';
      setTimeout(function () { flash.remove(); }, 400);
    }, 4500);
  });

});