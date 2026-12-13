<!doctype html>
<html lang="id" data-type="software" data-radius="soft" data-buttons="solid" data-motion="live">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="page-type" content="software">
    <meta name="site-kind" content="software">
    <meta name="description" content="Masuk ke MyPadi untuk memantau kesehatan tanaman padi.">
    <meta name="theme-color" content="#e9eee4">
    <meta property="og:title" content="Masuk · MyPadi">
    <meta property="og:description" content="Masuk untuk melanjutkan ke dashboard MyPadi.">
    <title>Masuk · MyPadi</title>
    <link rel="icon" href="{{ asset('assets/icons/mypadi.svg') }}" type="image/svg+xml">
    @vite(['resources/css/app.css', 'resources/js/app.js'])
</head>
<body>
    <a class="skip-link" href="#login-form">Lewati ke formulir masuk</a>
    <main class="login-shell" id="top">
        <section class="login-story" aria-labelledby="login-story-title">
            <div class="login-brand">
                <img src="{{ asset('assets/icons/mypadi.svg') }}" alt="" width="36" height="36">
                <span>MyPadi</span>
            </div>
            <div class="story-copy" data-enter>
                <p class="story-kicker">Catatan kesehatan tanaman</p>
                <h1 id="login-story-title">Kenali kondisi padi, satu pemeriksaan dalam satu waktu.</h1>
                <p>Simpan hasil pemeriksaan daun dan ikuti catatan setiap petak dari waktu ke waktu.</p>
            </div>
        </section>

        <section class="login-form-panel" aria-labelledby="welcome-heading">
            <div class="login-form-content" data-enter>
                <div class="form-heading">
                    <p class="form-kicker">Akun MyPadi</p>
                    <h2 id="welcome-heading">Masuk ke akun</h2>
                    <p>Lanjutkan ke catatan pemeriksaan dan perkembangan petak Anda.</p>
                </div>

                <form id="login-form" action="{{ route('login.store') }}" method="post" novalidate>
                    @csrf
                    <div class="form-field">
                        <label for="username">Nama pengguna</label>
                        <div class="input-wrap @error('username') has-error @enderror">
                            <i class="input-icon" data-lucide="user-round" aria-hidden="true"></i>
                            <input id="username" name="username" type="text" value="{{ old('username') }}" placeholder="Masukkan nama pengguna" autocomplete="username" autocapitalize="none" spellcheck="false" required aria-describedby="username-error" @error('username') aria-invalid="true" @enderror>
                        </div>
                        <p class="field-error" id="username-error" role="alert" @unless($errors->has('username')) hidden @endunless>{{ $errors->first('username') }}</p>
                    </div>

                    <div class="form-field">
                        <label for="password">Kata sandi</label>
                        <div class="input-wrap @error('password') has-error @enderror">
                            <i class="input-icon" data-lucide="lock-keyhole" aria-hidden="true"></i>
                            <input id="password" name="password" type="password" placeholder="Masukkan kata sandi" autocomplete="current-password" required aria-describedby="password-error" @error('password') aria-invalid="true" @enderror>
                            <button class="visibility-toggle" type="button" aria-label="Tampilkan kata sandi" aria-pressed="false" data-password-toggle>
                                <i data-lucide="eye" aria-hidden="true" data-eye-show></i>
                                <i data-lucide="eye-off" aria-hidden="true" data-eye-hide hidden></i>
                            </button>
                        </div>
                        <p class="field-error" id="password-error" role="alert" @unless($errors->has('password')) hidden @endunless>{{ $errors->first('password') }}</p>
                    </div>

                    <div class="form-options">
                        <label class="remember-option" for="remember">
                            <input id="remember" name="remember" type="checkbox" value="1" @checked(old('remember'))>
                            <span class="checkmark" aria-hidden="true"></span>
                            <span>Ingat saya</span>
                        </label>
                    </div>

                    <button class="submit-button" type="submit">
                        <span data-submit-label>Masuk</span>
                        <i class="icon" data-lucide="arrow-right" aria-hidden="true"></i>
                    </button>
                </form>
            </div>

            <footer class="login-footer"><span>© 2026 MyPadi. Hak cipta dilindungi.</span></footer>
        </section>
    </main>
</body>
</html>
