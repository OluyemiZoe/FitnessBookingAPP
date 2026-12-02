import { useRef, useState } from "react";

import PageHeader from "../components/layout/PageHeader";
import Button from "../components/ui/Button";
import Avatar from "../components/ui/Avatar";
import Card from "../components/ui/Card";
import Input from "../components/ui/Input";
import { useAction } from "../hooks/useAction";
import { useAuth } from "../hooks/useAuth";
import { userService } from "../services/userService";
import { useToast } from "../hooks/useToast";
import { AVATAR_TYPES, MAX_AVATAR_BYTES, MIN_PASSWORD_LENGTH, ROLE_LABELS } from "../utils/constants";

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const toast = useToast();
  const fileInput = useRef(null);

  const [name, setName] = useState(user.name);
  const [email, setEmail] = useState(user.email);

  const [passwords, setPasswords] = useState({ current: "", next: "", confirm: "" });
  const [passwordErrors, setPasswordErrors] = useState({});

  const { run: saveDetails, pending: savingDetails } = useAction(
    (payload) => userService.update(user.id, payload),
    { successMessage: "Profile updated" }
  );

  const { run: savePassword, pending: savingPassword } = useAction(
    (payload) => userService.update(user.id, payload),
    { successMessage: "Password changed" }
  );

  const { run: uploadPicture, pending: uploading } = useAction(
    (file) => userService.uploadAvatar(file),
    { successMessage: "Profile picture updated" }
  );

  const { run: removePicture, pending: removing } = useAction(
    () => userService.removeAvatar(),
    { successMessage: "Profile picture removed" }
  );

  async function handlePicture(event) {
    const file = event.target.files[0];

    // Let the same file be chosen again later.
    event.target.value = "";

    if (!file) return;

    if (!AVATAR_TYPES.includes(file.type)) {
      toast.error("Choose a JPEG, PNG or WebP image.");
      return;
    }

    if (file.size > MAX_AVATAR_BYTES) {
      toast.error("The image must be 2 MB or smaller.");
      return;
    }

    const result = await uploadPicture(file);

    if (result.ok) setUser(result.data);
  }

  async function handleRemovePicture() {
    const result = await removePicture();

    if (result.ok) setUser(result.data);
  }

  async function handleDetails(event) {
    event.preventDefault();

    const payload = {};

    if (name.trim() && name.trim() !== user.name) payload.name = name.trim();
    if (email.trim() && email.trim().toLowerCase() !== user.email) payload.email = email.trim();

    if (Object.keys(payload).length === 0) return;

    const result = await saveDetails(payload);

    if (result.ok) setUser(result.data);
  }

  async function handlePassword(event) {
    event.preventDefault();

    const found = {};

    if (!passwords.current) found.current = "Enter your current password";
    if (passwords.next.length < MIN_PASSWORD_LENGTH) {
      found.next = `Use at least ${MIN_PASSWORD_LENGTH} characters`;
    }
    if (passwords.confirm !== passwords.next) found.confirm = "Passwords do not match";

    setPasswordErrors(found);

    if (Object.keys(found).length > 0) return;

    const result = await savePassword({
      password: passwords.next,
      current_password: passwords.current
    });

    if (result.ok) setPasswords({ current: "", next: "", confirm: "" });
  }

  function updatePassword(field) {
    return (event) => setPasswords((current) => ({ ...current, [field]: event.target.value }));
  }

  return (
    <div className="mx-auto max-w-xl">
      <PageHeader title="Your profile" description={`Signed in as ${ROLE_LABELS[user.role]}.`} />

      <div className="space-y-6">
        <Card className="flex flex-col items-center gap-5 sm:flex-row">
          <Avatar user={user} size="lg" />

          <div className="text-center sm:text-left">
            <h2 className="text-base font-semibold text-slate-900">Profile picture</h2>
            <p className="mt-1 text-sm text-slate-500">JPEG, PNG or WebP, up to 2 MB.</p>

            <div className="mt-3 flex flex-wrap justify-center gap-2 sm:justify-start">
              <input
                ref={fileInput}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={handlePicture}
              />

              <Button size="sm" loading={uploading} onClick={() => fileInput.current.click()}>
                Upload photo
              </Button>

              {user.avatar_url && (
                <Button size="sm" variant="secondary" loading={removing} onClick={handleRemovePicture}>
                  Remove
                </Button>
              )}
            </div>
          </div>
        </Card>

        <Card>
          <h2 className="mb-4 text-base font-semibold text-slate-900">Details</h2>

          <form onSubmit={handleDetails} className="space-y-4">
            <Input label="Name" name="name" value={name} onChange={(e) => setName(e.target.value)} />
            <Input
              label="Email"
              name="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />

            <Button type="submit" loading={savingDetails}>
              Save changes
            </Button>
          </form>
        </Card>

        <Card>
          <h2 className="mb-4 text-base font-semibold text-slate-900">Change password</h2>

          <form onSubmit={handlePassword} className="space-y-4" noValidate>
            <Input
              label="Current password"
              name="current"
              type="password"
              autoComplete="current-password"
              value={passwords.current}
              onChange={updatePassword("current")}
              error={passwordErrors.current}
            />
            <Input
              label="New password"
              name="next"
              type="password"
              autoComplete="new-password"
              value={passwords.next}
              onChange={updatePassword("next")}
              error={passwordErrors.next}
            />
            <Input
              label="Confirm new password"
              name="confirm"
              type="password"
              autoComplete="new-password"
              value={passwords.confirm}
              onChange={updatePassword("confirm")}
              error={passwordErrors.confirm}
            />

            <Button type="submit" loading={savingPassword}>
              Change password
            </Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
