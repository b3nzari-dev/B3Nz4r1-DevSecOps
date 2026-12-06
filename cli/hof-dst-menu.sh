#!/usr/bin/env bash

HOF_DST_SCRIPT="$(readlink -f -- "${BASH_SOURCE[0]}")"
HOF_DST_ROOT="$(cd -- "$(dirname -- "$HOF_DST_SCRIPT")/.." && pwd)"

if [[ -z "${KITTY_WINDOW_ID:-}" &&
      -z "${HOF_DST_KITTY_RELAUNCHED:-}" ]] &&
   command -v kitty >/dev/null 2>&1; then
    export HOF_DST_KITTY_RELAUNCHED=1
    exec kitty --config NONE --directory "$HOF_DST_ROOT" "$HOF_DST_SCRIPT" "$@"
fi

# HOF DST interactive terminal entry point (Linux and macOS).
set -u

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
source "$SCRIPT_DIR/lib/input_validation.sh"
source "$SCRIPT_DIR/lib/terminal_output.sh"
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)/container_audit.sh"
LOGO_COMPACT="$SCRIPT_DIR/assets/hof-dst-logo-58.ans"
LOGO_MEDIUM="$SCRIPT_DIR/assets/hof-dst-logo-70.ans"
LOGO_WIDE="$SCRIPT_DIR/assets/hof-dst-logo-82.ans"
LOGO_ULTRA="$SCRIPT_DIR/assets/hof-dst-logo-94.ans"
GITHUB_URL="https://github.com/b3nzari-dev/B3Nz4R1-DevSecOps"
PYTHON_BIN="${PYTHON:-python3}"

# Enable true-colour only on an interactive colour-capable terminal.
if [[ -t 1 && -z "${NO_COLOR:-}" && "${TERM:-dumb}" != "dumb" ]]; then
    RESET=$'\033[0m'
    WHITE=$'\033[1;97m'
    DIM=$'\033[2m'
    GREEN=$'\033[38;2;46;204;113m'
    RED=$'\033[38;2;255;75;85m'
    YELLOW=$'\033[38;2;255;210;60m'
    CYAN=$'\033[38;2;24;199;237m'
    PURPLE=$'\033[38;2;207;67;233m'
else
    RESET=''; WHITE=''; DIM=''; GREEN=''; RED=''; YELLOW=''; CYAN=''; PURPLE=''
fi

terminal_width() {
    local width
    width="$(tput cols 2>/dev/null || printf '80')"
    [[ "$width" =~ ^[0-9]+$ ]] || width=80
    printf '%s' "$width"
}

center_plain() {
    local value="$1" width padding
    width="$(terminal_width)"
    padding=$(( (width - ${#value}) / 2 ))
    (( padding < 0 )) && padding=0
    printf '%*s%s\n' "$padding" '' "$value"
}

show_logo() {
    local image_logo
    image_logo="$(cd -- "$SCRIPT_DIR/.." && pwd)/branding/hof-dst-master.png"

    if [[ -n "${KITTY_WINDOW_ID:-}" ]] && command -v kitten >/dev/null 2>&1 && [[ -s "$image_logo" ]]; then
        kitten icat --align center --scale-up "$image_logo"
        printf '\n'
        return
    fi

    printf '%b' "$WHITE"
    center_plain 'HOF'
    center_plain 'DST'
    center_plain '(Developer Security Toolkit)'
    printf '%b' "$RESET"
}

show_brand_line() {
    local width text_len padding
    width="$(terminal_width)"
    # Visible text: HASH OVER FLOW — DEVELOPER SECURITY TOOLKIT
    text_len=46
    padding=$(( (width - text_len) / 2 ))
    (( padding < 0 )) && padding=0
    printf '%*s' "$padding" ''
    printf '%bHASH OVER FLOW%b — %bDEVELOPER SECURITY TOOLKIT%b\n' \
        "$CYAN" "$WHITE" "$PURPLE" "$RESET"
}

show_menu() {
    if [[ -t 1 ]]; then
        printf '\033[2J\033[H'
    fi
    show_logo
    printf '\n'
    show_brand_line
    printf '\n'
    printf '%b────────────────────────────────────────────────────────────────────────%b\n' "$CYAN" "$RESET"
    printf '\n'
    printf '  %b[1]%b  %bHoFPI — Package Inspector%b\n' $YELLOW "$RESET" "$WHITE" "$RESET"
    printf '  %b[2]%b  %bRepository Hygiene%b\n' $YELLOW "$RESET" "$WHITE" "$RESET"
    printf '  %b[3]%b  %bDependency Inventory%b\n' $YELLOW "$RESET" "$WHITE" "$RESET"
    printf '  %b[4]%b  %bWorkflow Security Audit%b\n' $YELLOW "$RESET" "$WHITE" "$RESET"
    printf '  %b[5]%b  %bEnsuring Data Integrity — SHA-256%b\n' $YELLOW "$RESET" "$WHITE" "$RESET"
    printf '  %b[6]%b  %bInfrastructure as Code (IaC) Security Analysis%b\n' $YELLOW "$RESET" "$WHITE" "$RESET"
    printf '  %b[7]%b  %bHelp and Information%b\n' $YELLOW "$RESET" "$WHITE" "$RESET"
    printf '  %b[8]%b  %bStar us on GitHub%b\n' $RED "$RESET" "$WHITE" "$RESET"
    printf '  %b[0]%b  %bExit%b\n' $YELLOW "$RESET" "$WHITE" "$RESET"
    printf '\n'
    printf '%b──────────────────────────────────────────────────────────────%b%b────────────────%b\n' \
        "$CYAN" "$RESET" "$PURPLE" "$RESET"
    printf '\n'
}

show_tool_help() {
    local script="$1" label="$2" path="$PROJECT_ROOT/tools/$1"
    printf '\n%b%s%b\n\n' "$CYAN" "$label" "$RESET"
    if [[ ! -f "$path" ]]; then
        printf '%bTool file not found:%b %s\n' "$RED" "$RESET" "$path"
    elif ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
        printf '%bPython 3 is required but was not found.%b\n' "$RED" "$RESET"
    else
        "$PYTHON_BIN" "$path" --help
    fi
    printf '\n'
    read -r -p 'Press Enter to return to the main menu...' _ || true
}

show_information() {
    printf '\n%bHOF — Hash Over Flow%b\n' "$CYAN" "$RESET"
    printf '%bDeveloper Security Toolkit%b\n' "$WHITE" "$RESET"
    printf '%b────────────────────────────────────────────────────────%b\n' "$CYAN" "$RESET"

    printf '\n%bUI SECURITY STATUS%b\n' "$PURPLE" "$RESET"
    printf '  %b[ HARDENED BY HOF DST ]%b\n' "$GREEN" "$RESET"

    printf '\n%bPROTECTION SCOPE%b\n' "$YELLOW" "$RESET"
    printf '  %b•%b Command injection\n' "$GREEN" "$RESET"
    printf '  %b•%b Unsafe shell execution\n' "$GREEN" "$RESET"
    printf '  %b•%b Untrusted input handling\n' "$GREEN" "$RESET"
    printf '  %b•%b Terminal escape injection\n' "$GREEN" "$RESET"

    printf '\n%bINFRASTRUCTURE AS CODE (IaC) SECURITY%b\n' "$PURPLE" "$RESET"
    printf '  Option [6]: Docker, Podman and Kubernetes configuration analysis\n'
    printf '  Read-only static analysis with severity and remediation guidance.\n'
    printf '  No container execution or live cluster inspection.\n'


    printf '\n%b────────────────────────────────────────────────────────%b\n' "$CYAN" "$RESET"

    printf '\n%bCOPYRIGHT%b\n' "$PURPLE" "$RESET"
    printf '  Copyright (c) 2026 B3Nz4R1-DevSecOps\n'

    printf '\n%bPLATFORM SUPPORT%b\n' "$PURPLE" "$RESET"
    printf '  Linux and macOS\n'

    printf '\n%bRUNTIME%b\n' "$PURPLE" "$RESET"
    if command -v "$PYTHON_BIN" >/dev/null 2>&1; then
        "$PYTHON_BIN" --version
        if ! "$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)'; then
            printf '%b  Python 3.11 or newer is required.%b\n' "$YELLOW" "$RESET"
        fi
    else
        printf '%b  Python 3 was not found on PATH.%b\n' "$YELLOW" "$RESET"
    fi

    printf '\n%bSOURCE REPOSITORY%b\n' "$PURPLE" "$RESET"
    printf '  %s\n' "$GITHUB_URL"

    printf '\n%b────────────────────────────────────────────────────────%b\n' "$CYAN" "$RESET"
    read -r -p 'Press Enter to return to the main menu...' _ || true
}
open_github() {
    printf '\nGitHub: %s\n' "$GITHUB_URL"
    if command -v xdg-open >/dev/null 2>&1; then
        xdg-open "$GITHUB_URL" >/dev/null 2>&1 &
        printf 'Opened the repository in your browser. Use GitHub Star to support the project.\n'
    elif command -v open >/dev/null 2>&1; then
        open "$GITHUB_URL" >/dev/null 2>&1
        printf 'Opened the repository in your browser. Use GitHub Star to support the project.\n'
    else
        printf 'Open the URL above and select Star on GitHub.\n'
    fi
    printf '\n'
    read -r -p 'Press Enter to return to the main menu...' _ || true
}





package_inspector() {
    local choice package_name

    while true; do
        printf '\n%bHoFPI — Package Inspector%b\n\n' "$PURPLE" "$RESET"
        printf '  [1] Debian/Linux — dpkg and APT\n'
        printf '  [2] Red Hat/Fedora — DNF and RPM\n'
        printf '  [3] Arch Linux — pacman\n'
        printf '  [4] Alpine Linux — APK\n'
        printf '  [5] macOS/Linux — Homebrew\n'
        printf '  [6] Python — pip\n'
        printf '  [7] JavaScript — npm\n'
        printf '  [0] Back\n\n'
        printf 'HoFPI > '
        IFS= read -r choice || return

        case "$choice" in
            1)
                printf '\nDebian package name: '
                IFS= read -r package_name || package_name=""
                if ! hofdst_validate_package_name debian "$package_name"; then
                    printf '%bInvalid debian package identifier.%b\n' "$RED" "$RESET"
                    continue
                fi
                if [[ -n "$package_name" ]]; then
                    if command -v dpkg-query >/dev/null 2>&1; then
                        hofdst_run_sanitized dpkg-query -W \
                            -f='Package: ${binary:Package}\nStatus: ${db:Status-Status}\nVersion: ${Version}\n' \
                            "$package_name" 2>/dev/null || true
                    else
                        printf 'dpkg unavailable.\n'
                    fi
                    if command -v apt-cache >/dev/null 2>&1; then
                        printf '\n=== APT POLICY ===\n'
                        hofdst_run_sanitized apt-cache policy "$package_name" || true
                    fi
                fi
                ;;
            2)
                printf '\nDNF/RPM package name: '
                IFS= read -r package_name || package_name=""
                if ! hofdst_validate_package_name rpm "$package_name"; then
                    printf '%bInvalid rpm package identifier.%b\n' "$RED" "$RESET"
                    continue
                fi
                if [[ -n "$package_name" ]]; then
                    if command -v rpm >/dev/null 2>&1; then
                        printf '\n=== INSTALLED RPM INFORMATION ===\n'
                        hofdst_run_sanitized rpm -qi "$package_name" || true
                        printf '\n=== RPM REQUIREMENTS ===\n'
                        hofdst_run_sanitized rpm -qR "$package_name" || true
                    fi
                    if command -v dnf >/dev/null 2>&1; then
                        printf '\n=== DNF INSTALLED PACKAGE ===\n'
                        hofdst_run_sanitized dnf repoquery --info --installed "$package_name" || true
                        printf '\n=== DNF REPOSITORY INFORMATION ===\n'
                        hofdst_run_sanitized dnf info "$package_name" || true
                    fi
                    if ! command -v rpm >/dev/null 2>&1 &&
                       ! command -v dnf >/dev/null 2>&1; then
                        printf 'DNF/RPM unavailable.\n'
                    fi
                fi
                ;;
            3)
                printf '\nArch Linux package name: '
                IFS= read -r package_name || package_name=""
                if ! hofdst_validate_package_name pacman "$package_name"; then
                    printf '%bInvalid pacman package identifier.%b\n' "$RED" "$RESET"
                    continue
                fi
                if [[ -n "$package_name" ]]; then
                    if command -v pacman >/dev/null 2>&1; then
                        printf '\n=== INSTALLED PACKAGE ===\n'
                        hofdst_run_sanitized pacman -Qi "$package_name" || true
                        printf '\n=== REPOSITORY INFORMATION ===\n'
                        hofdst_run_sanitized pacman -Si "$package_name" || true
                    else
                        printf 'Pacman unavailable.\n'
                    fi
                fi
                ;;
            4)
                printf '\nAlpine package name: '
                IFS= read -r package_name || package_name=""
                if ! hofdst_validate_package_name apk "$package_name"; then
                    printf '%bInvalid apk package identifier.%b\n' "$RED" "$RESET"
                    continue
                fi
                if [[ -n "$package_name" ]]; then
                    if command -v apk >/dev/null 2>&1; then
                        printf '\n=== PACKAGE INFORMATION ===\n'
                        hofdst_run_sanitized apk info -a "$package_name" || true
                        printf '\n=== PACKAGE DEPENDENCIES ===\n'
                        hofdst_run_sanitized apk info -R "$package_name" || true
                        printf '\n=== PACKAGE POLICY ===\n'
                        hofdst_run_sanitized apk policy "$package_name" || true
                    else
                        printf 'APK unavailable.\n'
                    fi
                fi
                ;;
            5)
                printf '\nHomebrew package/formula/cask name: '
                IFS= read -r package_name || package_name=""
                if ! hofdst_validate_package_name brew "$package_name"; then
                    printf '%bInvalid brew package identifier.%b\n' "$RED" "$RESET"
                    continue
                fi
                if [[ -n "$package_name" ]]; then
                    if command -v brew >/dev/null 2>&1; then
                        printf '\n=== HOMEBREW PACKAGE INFORMATION ===\n'
                        hofdst_run_sanitized brew info "$package_name" || true
                        printf '\n=== HOMEBREW DEPENDENCIES ===\n'
                        hofdst_run_sanitized brew deps "$package_name" || true
                        printf '\n=== INSTALLED DEPENDENTS ===\n'
                        hofdst_run_sanitized brew uses --installed "$package_name" || true
                    else
                        printf 'Homebrew unavailable.\n'
                    fi
                fi
                ;;
            6)
                printf '\nPython package name: '
                IFS= read -r package_name || package_name=""
                if ! hofdst_validate_package_name pip "$package_name"; then
                    printf '%bInvalid pip package identifier.%b\n' "$RED" "$RESET"
                    continue
                fi
                if [[ -n "$package_name" ]]; then
                    hofdst_run_sanitized python3 -m pip show "$package_name" || true
                fi
                ;;
            7)
                printf '\nnpm package name: '
                IFS= read -r package_name || package_name=""
                if ! hofdst_validate_package_name npm "$package_name"; then
                    printf '%bInvalid npm package identifier.%b\n' "$RED" "$RESET"
                    continue
                fi
                if [[ -n "$package_name" ]]; then
                    if command -v npm >/dev/null 2>&1; then
                        printf '\n=== NPM REGISTRY INFORMATION ===\n'
                        hofdst_run_sanitized npm view "$package_name" version description license --json || true
                        printf '\n=== GLOBAL INSTALLATION ===\n'
                        hofdst_run_sanitized npm ls -g "$package_name" --depth=0 || true
                        if [[ -f "$PROJECT_ROOT/package.json" ]]; then
                            printf '\n=== PROJECT INSTALLATION ===\n'
                            hofdst_run_sanitized npm ls --prefix "$PROJECT_ROOT" "$package_name" --depth=0 || true
                        fi
                    else
                        printf 'npm unavailable.\n'
                    fi
                fi
                ;;
            0) return ;;
            *) printf '%bInvalid selection.%b\n' "$RED" "$RESET" ;;
        esac

        read -r -p 'Press Enter to continue...' _ || true
    done
}



data_integrity() {
    local choice file expected actual actual_line manifest status

    if ! command -v sha256sum >/dev/null 2>&1; then
        printf '%bsha256sum is unavailable.%b\n' "$RED" "$RESET"
        return 1
    fi

    while true; do
        printf '\n%bENSURING DATA INTEGRITY — SHA-256%b\n\n' "$YELLOW" "$RESET"
        printf '  [1] Calculate file checksum\n'
        printf '  [2] Verify against expected SHA-256\n'
        printf '  [3] Verify an existing checksum manifest\n'
        printf '  [0] Back\n\n'
        printf 'INTEGRITY > '
        IFS= read -r choice || return

        case "$choice" in
            1)
                printf '\nFile path: '
                IFS= read -r file || file=""
                file="${file/#\~/$HOME}"

                if [[ ! -f "$file" || ! -r "$file" ]]; then
                    printf '%bFile not found or not readable.%b\n' "$RED" "$RESET"
                elif hofdst_run_sanitized sha256sum -- "$file"; then
                    :
                else
                    status=$?
                    printf '%bChecksum calculation failed (exit %s).%b\n' "$RED" "$status" "$RESET"
                fi
                ;;
            2)
                printf '\nFile path: '
                IFS= read -r file || file=""
                file="${file/#\~/$HOME}"

                if [[ ! -f "$file" || ! -r "$file" ]]; then
                    printf '%bFile not found or not readable.%b\n' "$RED" "$RESET"
                else
                    printf 'Expected SHA-256: '
                    IFS= read -r expected || expected=""

                    if [[ ! "$expected" =~ ^[[:xdigit:]]{64}$ ]]; then
                        printf '%bInvalid SHA-256 value.%b\n' "$RED" "$RESET"
                    elif actual_line="$(sha256sum < "$file" 2>/dev/null)"; then
                        actual="${actual_line%% *}"

                        if [[ ! "$actual" =~ ^[[:xdigit:]]{64}$ ]]; then
                            printf '%bUnable to parse calculated SHA-256.%b\n' "$RED" "$RESET"
                        elif [[ "${actual,,}" == "${expected,,}" ]]; then
                            printf '%bINTEGRITY VERIFIED — MATCH%b\n' "$GREEN" "$RESET"
                            printf 'Calculated: %s\n' "$actual"
                        else
                            printf '%bINTEGRITY FAILURE — MISMATCH%b\n' "$RED" "$RESET"
                            printf 'Calculated: %s\n' "$actual"
                        fi
                    else
                        status=$?
                        printf '%bUnable to read file for hashing (exit %s).%b\n' "$RED" "$status" "$RESET"
                    fi
                fi
                ;;
            3)
                printf '\nChecksum manifest path: '
                IFS= read -r manifest || manifest=""
                manifest="${manifest/#\~/$HOME}"

                if [[ ! -f "$manifest" || ! -r "$manifest" ]]; then
                    printf '%bManifest not found or not readable.%b\n' "$RED" "$RESET"
                elif hofdst_run_sanitized sha256sum --check --strict -- "$manifest"; then
                    printf '%bMANIFEST VERIFICATION PASSED%b\n' "$GREEN" "$RESET"
                else
                    status=$?
                    printf '%bMANIFEST VERIFICATION FAILED (exit %s)%b\n' "$RED" "$status" "$RESET"
                fi
                ;;
            0) return ;;
            *) printf '%bInvalid selection.%b\n' "$RED" "$RESET" ;;
        esac

        read -r -p 'Press Enter to continue...' _ || true
    done
}

while true; do
    show_menu
    printf '%bHOF-DST > %b' "$CYAN" "$RESET"
    read -r choice || { printf '\n'; break; }

    case "$choice" in
        1) package_inspector ;;
        2)
            printf '\n%bRepository Hygiene%b\n\n' "$WHITE" "$RESET"
            tool_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
            printf 'Repository path [%s]: ' "$tool_root"
            IFS= read -r scan_path || scan_path=""
            scan_path="${scan_path:-$tool_root}"

            case "$scan_path" in
                "~") scan_path="$HOME" ;;
                "~/"*) scan_path="$HOME/${scan_path#~/}" ;;
            esac

            [[ "$scan_path" = /* ]] || scan_path="$tool_root/$scan_path"

            if [[ ! -d "$scan_path" ]]; then
                printf '\n%bInvalid repository directory.%b\n' "$RED" "$RESET"
            else
                scan_path="$(realpath -- "$scan_path")"
                printf '\nScanning: %q\n\n' "$scan_path"
                if hofdst_run_sanitized python3 "$tool_root/tools/repo_hygiene.py" "$scan_path"; then
                    status=0
                else
                    status=$?
                fi
                printf '\nExit code: %s\n' "$status"
            fi

            read -r -p 'Press Enter to return to the main menu...' _ || true
            ;;
        3)
            printf '\n%bDependency Inventory%b\n\n' "$WHITE" "$RESET"
            tool_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
            printf 'Repository path [%s]: ' "$tool_root"
            IFS= read -r scan_path || scan_path=""
            scan_path="${scan_path:-$tool_root}"

            case "$scan_path" in
                "~") scan_path="$HOME" ;;
                "~/"*) scan_path="$HOME/${scan_path#~/}" ;;
            esac

            [[ "$scan_path" = /* ]] || scan_path="$tool_root/$scan_path"

            if [[ ! -d "$scan_path" ]]; then
                printf '\n%bInvalid repository directory.%b\n' "$RED" "$RESET"
            else
                scan_path="$(realpath -- "$scan_path")"
                printf '\nScanning: %q\n\n' "$scan_path"
                if hofdst_run_sanitized python3 "$tool_root/tools/dependency_inventory.py" "$scan_path"; then
                    status=0
                else
                    status=$?
                fi
                printf '\nExit code: %s\n' "$status"
            fi

            read -r -p 'Press Enter to return to the main menu...' _ || true
            ;;
        4)
            printf '\n%bWorkflow Security Audit%b\n\n' "$WHITE" "$RESET"
            tool_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
            printf 'Repository path [%s]: ' "$tool_root"
            IFS= read -r scan_path || scan_path=""
            scan_path="${scan_path:-$tool_root}"

            case "$scan_path" in
                "~") scan_path="$HOME" ;;
                "~/"*) scan_path="$HOME/${scan_path#~/}" ;;
            esac

            [[ "$scan_path" = /* ]] || scan_path="$tool_root/$scan_path"

            if [[ ! -d "$scan_path" ]]; then
                printf '\n%bInvalid repository directory.%b\n' "$RED" "$RESET"
            else
                scan_path="$(realpath -- "$scan_path")"
                printf '\nAuditing: %q\n\n' "$scan_path"
                if hofdst_run_sanitized python3 "$tool_root/tools/workflow_audit.py" "$scan_path"; then
                    status=0
                else
                    status=$?
                fi
                printf '\nExit code: %s\n' "$status"
            fi

            read -r -p 'Press Enter to return to the main menu...' _ || true
            ;;
        7) show_information ;;
        8) open_github ;;
        0)
            clear
            show_logo

            term_cols="$(terminal_width)"
            GOLD=$'\033[1;38;2;212;175;55m'
            PURPLE=$'\033[38;2;180;120;255m'
            WHITE=$'\033[1;38;2;245;245;245m'
            DIM=$'\033[2;38;2;160;160;160m'

            center_exit_line() {
                local message="$1" style="$2"
                local padding
                padding=$(( (term_cols - ${#message}) / 2 ))
                (( padding < 0 )) && padding=0
                printf '%*s%b%s%b\n' "$padding" "" "$style" "$message" "$RESET"
            }

            printf '\n'
            center_exit_line '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━' "$GOLD"
            printf '\n'
            center_exit_line '✦  SESSION CLOSED  ✦' "$GOLD"
            center_exit_line 'H A S H   O V E R   F L O W' "$PURPLE"
            printf '\n'
            center_exit_line 'Thank you for being part of the' "$WHITE"
            center_exit_line 'HOFDST Project.' "$WHITE"
            printf '\n'
            center_exit_line 'Designed with Purpose.' "$DIM"
            center_exit_line 'Proudly Developed by' "$DIM"
            center_exit_line 'B3Nz4R1-DevSecOps' "$GOLD"
            printf '\n'
            center_exit_line '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━' "$GOLD"
            printf '\n'
            center_exit_line 'Press Enter to close HOF DST' "$PURPLE"
            center_exit_line 'Until next time.' "$DIM"
            printf '\n'

            read -r _ || true
            exit 0
            ;;
        5) data_integrity ;;
        6) hof_dst_container_audit_menu ;;
        *) printf '\n%bInvalid selection. Choose 1, 2, 3, 4, 5, 6, 7, 8 or 0.%b\n' "$RED" "$RESET"; read -r -p 'Press Enter to continue...' _ || true ;;

    esac
done
